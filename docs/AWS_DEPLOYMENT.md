# AWS deployment guide

How to build the whole AWS environment from scratch with the AWS CLI so it can be rebuilt exactly. Every configuration choice (VPC, subnets, route tables, security groups, launch template, Auto Scaling Group, load balancer, IAM, monitoring) is documented here with the reason. The values below are the ones this project runs with in `ap-southeast-2`.

## 0. Design and why

| Choice | Value | Why |
|---|---|---|
| Region / zones | ap-southeast-2 (Sydney), zones `a` and `b` | closest region to the group, two zones for HA |
| VPC | `10.0.0.0/16` | room for all subnets |
| Public subnets | `10.0.1.0/24` (a), `10.0.2.0/24` (b) | hold only the ALB and the NAT gateway |
| Private app subnets | `10.0.11.0/24` (a), `10.0.12.0/24` (b) | EC2 instances, no public IPs |
| Private DB subnets | `10.0.21.0/24` (a), `10.0.22.0/24` (b) | RDS only, no route to the internet |
| Internet | 1 Internet Gateway, 1 NAT gateway in subnet a | instances need outbound access to pull images and packages; one NAT keeps cost low (outbound-only single point of failure, documented trade-off) |
| ALB | internet-facing, HTTP 80, rule `/api/*` to backend group (port 8000, health `/api/health`), default to frontend group (port 8080, health `/healthz`) | path routing, a health check per service |
| Security groups | `alb-sg`: 80 from the internet. `app-sg`: 8080 and 8000 from `alb-sg` only. `db-sg`: 5432 from `app-sg` only. No SSH anywhere | instances only accept load balancer traffic; use SSM Session Manager |
| Compute | launch template (t3.micro, Amazon Linux 2023, IMDSv2 required) and an ASG: min 2, max 4, both app subnets | HA plus scaling |
| Scaling policy | target tracking, average CPU 40% | scale out under load, in afterwards |
| Database | RDS PostgreSQL 16, db.t4g.micro, private, encrypted | add `--multi-az` in step 4 if you want a standby database (about double cost) |
| Service discovery | locally by Compose service names (`backend:8000`); on AWS through ALB path routing | the browser always calls `/api/...` on the same host |
| Secrets | SSM Parameter Store SecureString (`/tracker/database-url`, `/tracker/jwt-secret`); GitHub holds only role ARNs and scanner tokens | nothing secret in git |
| IAM | three roles: `tracker-instance-role` (EC2), `tracker-ci-role` (push to ECR), `tracker-deploy-role` (SSM and ASG), both CI roles via GitHub OIDC, no access keys | least privilege |

Rolling deploy: the pipeline writes the new tag into SSM and starts an ASG instance refresh. Each new instance boots from the launch template, reads the tag, pulls from ECR and starts `docker-compose.prod.yml`. Capacity never drops (launch before terminate).

Where to run the commands: any shell with the AWS CLI logged in (this project used Git Bash on Windows with `aws login --profile tracker`; run `export AWS_PROFILE=tracker MSYS_NO_PATHCONV=1` first, because Git Bash otherwise rewrites arguments that start with `/`, such as `/tracker/image-tag`). AWS CloudShell also works. Run the commands from the repository root so `scripts/instance_bootstrap.sh` exists, and keep the generated JSON files outside the repository (for example in `~/tracker-aws`).

## 1. Account safety first
Console, Billing, Budgets, create a monthly budget of 20 USD with an email alert at 80%. Billing exposes costs only to you; if it's your own account also turn on "IAM user access to billing". Approximate cost while the stack runs: NAT gateway about 1.1 USD per day, 2 x t3.micro about 0.5 USD per day, ALB about 0.6 USD per day, RDS about 0.5 USD per day. Scale to zero when you are not testing (step 11).

## 2. Variables, network
```bash
export AWS_REGION=ap-southeast-2
export AWS_DEFAULT_REGION=$AWS_REGION
export AZ1=${AWS_REGION}a AZ2=${AWS_REGION}b
export GH_REPO=Tawseen-Majid/Tracker-app
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

VPC=$(aws ec2 create-vpc --cidr-block 10.0.0.0/16 --tag-specifications 'ResourceType=vpc,Tags=[{Key=Name,Value=tracker-vpc}]' --query Vpc.VpcId --output text)
aws ec2 modify-vpc-attribute --vpc-id $VPC --enable-dns-hostnames

mk_subnet() { aws ec2 create-subnet --vpc-id $VPC --cidr-block $1 --availability-zone $2 --tag-specifications "ResourceType=subnet,Tags=[{Key=Name,Value=$3}]" --query Subnet.SubnetId --output text; }
PUB1=$(mk_subnet 10.0.1.0/24  $AZ1 tracker-public-a)
PUB2=$(mk_subnet 10.0.2.0/24  $AZ2 tracker-public-b)
APP1=$(mk_subnet 10.0.11.0/24 $AZ1 tracker-app-a)
APP2=$(mk_subnet 10.0.12.0/24 $AZ2 tracker-app-b)
DB1=$(mk_subnet  10.0.21.0/24 $AZ1 tracker-db-a)
DB2=$(mk_subnet  10.0.22.0/24 $AZ2 tracker-db-b)

IGW=$(aws ec2 create-internet-gateway --query InternetGateway.InternetGatewayId --output text)
aws ec2 attach-internet-gateway --internet-gateway-id $IGW --vpc-id $VPC

EIP=$(aws ec2 allocate-address --domain vpc --query AllocationId --output text)
NAT=$(aws ec2 create-nat-gateway --subnet-id $PUB1 --allocation-id $EIP --query NatGateway.NatGatewayId --output text)
aws ec2 wait nat-gateway-available --nat-gateway-ids $NAT

# Public route table: internet through the IGW
RT_PUB=$(aws ec2 create-route-table --vpc-id $VPC --query RouteTable.RouteTableId --output text)
aws ec2 create-route --route-table-id $RT_PUB --destination-cidr-block 0.0.0.0/0 --gateway-id $IGW
aws ec2 associate-route-table --route-table-id $RT_PUB --subnet-id $PUB1
aws ec2 associate-route-table --route-table-id $RT_PUB --subnet-id $PUB2

# Private route table for the app subnets: outbound through the NAT gateway
RT_APP=$(aws ec2 create-route-table --vpc-id $VPC --query RouteTable.RouteTableId --output text)
aws ec2 create-route --route-table-id $RT_APP --destination-cidr-block 0.0.0.0/0 --nat-gateway-id $NAT
aws ec2 associate-route-table --route-table-id $RT_APP --subnet-id $APP1
aws ec2 associate-route-table --route-table-id $RT_APP --subnet-id $APP2
# DB subnets keep the default (local-only) route table: no internet at all.
```
Keep this shell session open, or write the IDs down (`echo $VPC $PUB1 ...`): later steps use the variables. If the session closes, re-create the variables from the console (VPC and subnet IDs) before the next steps.

## 3. Security groups
```bash
mk_sg() { aws ec2 create-security-group --group-name $1 --description "$1" --vpc-id $VPC --query GroupId --output text; }
ALB_SG=$(mk_sg tracker-alb)
APP_SG=$(mk_sg tracker-app)
DB_SG=$(mk_sg tracker-db)

aws ec2 authorize-security-group-ingress --group-id $ALB_SG --protocol tcp --port 80 --cidr 0.0.0.0/0
aws ec2 authorize-security-group-ingress --group-id $APP_SG --protocol tcp --port 8080 --source-group $ALB_SG
aws ec2 authorize-security-group-ingress --group-id $APP_SG --protocol tcp --port 8000 --source-group $ALB_SG
aws ec2 authorize-security-group-ingress --group-id $DB_SG  --protocol tcp --port 5432 --source-group $APP_SG
```
There is deliberately no port 22 rule. Use Session Manager (section 12).

## 4. ECR (immutable tags) and RDS
```bash
for r in tracker-backend tracker-frontend; do
  aws ecr create-repository --repository-name $r --image-tag-mutability IMMUTABLE \
    --image-scanning-configuration scanOnPush=true --encryption-configuration encryptionType=AES256
done

aws rds create-db-subnet-group --db-subnet-group-name tracker-db --db-subnet-group-description tracker --subnet-ids $DB1 $DB2
DB_PASS=$(openssl rand -base64 24 | tr -dc 'A-Za-z0-9' | head -c 24)
aws rds create-db-instance --db-instance-identifier tracker-db --engine postgres --engine-version 16 \
  --db-instance-class db.t4g.micro --allocated-storage 20 --storage-type gp3 --storage-encrypted \
  --db-name tracker --master-username tracker --master-user-password "$DB_PASS" \
  --vpc-security-group-ids $DB_SG --db-subnet-group-name tracker-db --no-publicly-accessible \
  --backup-retention-period 1
aws rds wait db-instance-available --db-instance-identifier tracker-db
DB_HOST=$(aws rds describe-db-instances --db-instance-identifier tracker-db --query 'DBInstances[0].Endpoint.Address' --output text)

# Secrets go to Parameter Store, never to git. The password is letters and digits only, so no URL encoding is needed.
aws ssm put-parameter --name /tracker/database-url --type SecureString \
  --value "postgresql+psycopg://tracker:${DB_PASS}@${DB_HOST}:5432/tracker?sslmode=require"
aws ssm put-parameter --name /tracker/jwt-secret --type SecureString --value "$(openssl rand -hex 32)"
unset DB_PASS
```
`wait db-instance-available` takes 5 to 10 minutes.

## 5. IAM: three roles, no access keys
```bash
# 5a. EC2 instance role
cat > ec2-trust.json <<'EOF'
{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ec2.amazonaws.com"},"Action":"sts:AssumeRole"}]}
EOF
cat > instance-policy.json <<EOF
{"Version":"2012-10-17","Statement":[
 {"Effect":"Allow","Action":"ecr:GetAuthorizationToken","Resource":"*"},
 {"Effect":"Allow","Action":["ecr:BatchGetImage","ecr:GetDownloadUrlForLayer","ecr:BatchCheckLayerAvailability"],
  "Resource":["arn:aws:ecr:$AWS_REGION:$ACCOUNT_ID:repository/tracker-backend","arn:aws:ecr:$AWS_REGION:$ACCOUNT_ID:repository/tracker-frontend"]},
 {"Effect":"Allow","Action":"ssm:GetParameter","Resource":"arn:aws:ssm:$AWS_REGION:$ACCOUNT_ID:parameter/tracker/*"},
 {"Effect":"Allow","Action":["logs:CreateLogStream","logs:PutLogEvents"],"Resource":"arn:aws:logs:$AWS_REGION:$ACCOUNT_ID:log-group:/tracker/*:*"}
]}
EOF
aws iam create-role --role-name tracker-instance-role --assume-role-policy-document file://ec2-trust.json
aws iam attach-role-policy --role-name tracker-instance-role --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore
aws iam attach-role-policy --role-name tracker-instance-role --policy-arn arn:aws:iam::aws:policy/CloudWatchAgentServerPolicy
aws iam put-role-policy --role-name tracker-instance-role --policy-name tracker-instance --policy-document file://instance-policy.json
aws iam create-instance-profile --instance-profile-name tracker-instance-profile
aws iam add-role-to-instance-profile --instance-profile-name tracker-instance-profile --role-name tracker-instance-role

# 5b. GitHub OIDC provider (once per account)
aws iam create-open-id-connect-provider --url https://token.actions.githubusercontent.com --client-id-list sts.amazonaws.com

# 5c. Trust policy: only workflows of THIS repo running on main may assume the CI and deploy roles
cat > gh-trust.json <<EOF
{"Version":"2012-10-17","Statement":[{"Effect":"Allow",
 "Principal":{"Federated":"arn:aws:iam::$ACCOUNT_ID:oidc-provider/token.actions.githubusercontent.com"},
 "Action":"sts:AssumeRoleWithWebIdentity",
 "Condition":{"StringEquals":{
   "token.actions.githubusercontent.com:aud":"sts.amazonaws.com",
   "token.actions.githubusercontent.com:sub":"repo:$GH_REPO:ref:refs/heads/main"}}}]}
EOF

# NOTE: GitHub may issue tokens whose subject contains numeric IDs, e.g.
#   repo:OWNER@<owner id>/REPO@<repo id>:ref:refs/heads/main
# If AssumeRoleWithWebIdentity is denied, find the real subject in CloudTrail (event AssumeRoleWithWebIdentity,
# errorMessage) and make "sub" a list holding both forms. Then update both roles:
#   aws iam update-assume-role-policy --role-name tracker-ci-role --policy-document file://gh-trust.json
#   aws iam update-assume-role-policy --role-name tracker-deploy-role --policy-document file://gh-trust.json

# 5d. CI role: may only push to the two ECR repositories
cat > ci-policy.json <<EOF
{"Version":"2012-10-17","Statement":[
 {"Effect":"Allow","Action":"ecr:GetAuthorizationToken","Resource":"*"},
 {"Effect":"Allow","Action":["ecr:BatchCheckLayerAvailability","ecr:InitiateLayerUpload","ecr:UploadLayerPart","ecr:CompleteLayerUpload","ecr:PutImage","ecr:DescribeImages"],
  "Resource":["arn:aws:ecr:$AWS_REGION:$ACCOUNT_ID:repository/tracker-backend","arn:aws:ecr:$AWS_REGION:$ACCOUNT_ID:repository/tracker-frontend"]}
]}
EOF
aws iam create-role --role-name tracker-ci-role --assume-role-policy-document file://gh-trust.json
aws iam put-role-policy --role-name tracker-ci-role --policy-name tracker-ci --policy-document file://ci-policy.json

# 5e. Deploy role: only the tracker SSM parameters and the tracker ASG
cat > deploy-policy.json <<EOF
{"Version":"2012-10-17","Statement":[
 {"Effect":"Allow","Action":["ssm:GetParameter","ssm:PutParameter"],"Resource":"arn:aws:ssm:$AWS_REGION:$ACCOUNT_ID:parameter/tracker/*"},
 {"Effect":"Allow","Action":"ecr:DescribeImages","Resource":["arn:aws:ecr:$AWS_REGION:$ACCOUNT_ID:repository/tracker-backend","arn:aws:ecr:$AWS_REGION:$ACCOUNT_ID:repository/tracker-frontend"]},
 {"Effect":"Allow","Action":["autoscaling:DescribeAutoScalingGroups","autoscaling:DescribeInstanceRefreshes"],"Resource":"*"},
 {"Effect":"Allow","Action":["autoscaling:StartInstanceRefresh","autoscaling:UpdateAutoScalingGroup"],
  "Resource":"arn:aws:autoscaling:$AWS_REGION:$ACCOUNT_ID:autoScalingGroup:*:autoScalingGroupName/tracker-asg"}
]}
EOF
aws iam create-role --role-name tracker-deploy-role --assume-role-policy-document file://gh-trust.json
aws iam put-role-policy --role-name tracker-deploy-role --policy-name tracker-deploy --policy-document file://deploy-policy.json
echo "CI role:     arn:aws:iam::$ACCOUNT_ID:role/tracker-ci-role"
echo "Deploy role: arn:aws:iam::$ACCOUNT_ID:role/tracker-deploy-role"
```
The OIDC trust policy (`gh-trust.json`) and the IAM roles page are two of the screenshots the brief asks for.

Next message: launch template, load balancer, Auto Scaling, monitoring, first deploy, demos, teardown.

## 6. Launch template
```bash
AMI=$(aws ssm get-parameter --name /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64 --query Parameter.Value --output text)
USERDATA=$(base64 -w0 "$REPO/scripts/instance_bootstrap.sh")   # REPO = path of this repository
cat > lt.json <<EOF
{"ImageId":"$AMI","InstanceType":"t3.micro",
 "IamInstanceProfile":{"Name":"tracker-instance-profile"},
 "SecurityGroupIds":["$APP_SG"],
 "MetadataOptions":{"HttpTokens":"required","HttpPutResponseHopLimit":2},
 "Monitoring":{"Enabled":true},
 "BlockDeviceMappings":[{"DeviceName":"/dev/xvda","Ebs":{"VolumeSize":20,"VolumeType":"gp3","DeleteOnTermination":true}}],
 "UserData":"$USERDATA"}
EOF
aws ec2 create-launch-template --launch-template-name tracker-lt --launch-template-data file://lt.json
```
No key pair, no public IP (the subnets are private), IMDSv2 required. If you change `instance_bootstrap.sh` later, create a new template version (`create-launch-template-version`) and set the ASG to `$Latest`.

## 7. Load balancer and target groups
```bash
ALB_ARN=$(aws elbv2 create-load-balancer --name tracker-alb --type application --scheme internet-facing \
  --subnets $PUB1 $PUB2 --security-groups $ALB_SG --query 'LoadBalancers[0].LoadBalancerArn' --output text)
ALB_DNS=$(aws elbv2 describe-load-balancers --load-balancer-arns $ALB_ARN --query 'LoadBalancers[0].DNSName' --output text)

mk_tg() { aws elbv2 create-target-group --name $1 --protocol HTTP --port $2 --vpc-id $VPC \
  --health-check-path $3 --health-check-interval-seconds 15 --healthy-threshold-count 2 --unhealthy-threshold-count 3 \
  --query 'TargetGroups[0].TargetGroupArn' --output text; }
TG_FE=$(mk_tg tracker-frontend 8080 /healthz)
TG_BE=$(mk_tg tracker-backend  8000 /api/health)
for tg in $TG_FE $TG_BE; do
  aws elbv2 modify-target-group-attributes --target-group-arn $tg --attributes Key=deregistration_delay.timeout_seconds,Value=30
done

LISTENER=$(aws elbv2 create-listener --load-balancer-arn $ALB_ARN --protocol HTTP --port 80 \
  --default-actions Type=forward,TargetGroupArn=$TG_FE --query 'Listeners[0].ListenerArn' --output text)
aws elbv2 create-rule --listener-arn $LISTENER --priority 10 \
  --conditions Field=path-pattern,Values='/api/*' --actions Type=forward,TargetGroupArn=$TG_BE
echo "Live link: http://$ALB_DNS"
```
This is plain HTTP on port 80. HTTPS needs a domain and an ACM certificate; it is optional for the brief, so mention it in the report as a known limitation.

## 8. Auto Scaling group
```bash
aws autoscaling create-auto-scaling-group --auto-scaling-group-name tracker-asg \
  --launch-template 'LaunchTemplateName=tracker-lt,Version=$Latest' \
  --min-size 0 --desired-capacity 0 --max-size 4 \
  --vpc-zone-identifier "$APP1,$APP2" \
  --target-group-arns $TG_FE $TG_BE \
  --health-check-type ELB --health-check-grace-period 180 --default-instance-warmup 180 \
  --tags Key=Name,Value=tracker,PropagateAtLaunch=true

aws autoscaling put-scaling-policy --auto-scaling-group-name tracker-asg --policy-name cpu-40 \
  --policy-type TargetTrackingScaling \
  --target-tracking-configuration '{"PredefinedMetricSpecification":{"PredefinedMetricType":"ASGAverageCPUUtilization"},"TargetValue":40.0}'
```
The group starts empty on purpose: the instances need an image in ECR first. The very first pipeline run (step 10) scales it to min 2 and desired 2 by itself (that is the "No running instances" branch in `scripts/deploy.sh`). Two zones, min 2, max 4, target tracking on CPU 40%: this is the evidence the brief asks for in the "High availability" and "Scalability" sections.

## 9. Monitoring: logs, SNS, alarms, dashboard
```bash
for g in backend frontend; do
  aws logs create-log-group --log-group-name /tracker/$g
  aws logs put-retention-policy --log-group-name /tracker/$g --retention-in-days 14
done
SNS_ARN=$(aws sns create-topic --name tracker-alerts --query TopicArn --output text)
aws sns subscribe --topic-arn $SNS_ARN --protocol email --notification-endpoint YOUR_EMAIL_HERE
# Open the confirmation email and click Confirm subscription.

ALB_DIM=${ALB_ARN#*loadbalancer/}
TG_BE_DIM=$(echo $TG_BE | cut -d: -f6)

aws cloudwatch put-metric-alarm --alarm-name tracker-unhealthy-hosts \
  --namespace AWS/ApplicationELB --metric-name UnHealthyHostCount \
  --dimensions Name=TargetGroup,Value=$TG_BE_DIM Name=LoadBalancer,Value=$ALB_DIM \
  --statistic Maximum --period 60 --evaluation-periods 1 --threshold 1 \
  --comparison-operator GreaterThanOrEqualToThreshold --treat-missing-data notBreaching --alarm-actions $SNS_ARN

aws cloudwatch put-metric-alarm --alarm-name tracker-alb-5xx \
  --namespace AWS/ApplicationELB --metric-name HTTPCode_Target_5XX_Count \
  --dimensions Name=LoadBalancer,Value=$ALB_DIM \
  --statistic Sum --period 60 --evaluation-periods 2 --threshold 5 \
  --comparison-operator GreaterThanOrEqualToThreshold --treat-missing-data notBreaching --alarm-actions $SNS_ARN

aws cloudwatch put-metric-alarm --alarm-name tracker-high-cpu \
  --namespace AWS/EC2 --metric-name CPUUtilization --dimensions Name=AutoScalingGroupName,Value=tracker-asg \
  --statistic Average --period 300 --evaluation-periods 2 --threshold 70 \
  --comparison-operator GreaterThanOrEqualToThreshold --treat-missing-data notBreaching --alarm-actions $SNS_ARN

cat > dash.json <<EOF
{"widgets":[
{"type":"metric","x":0,"y":0,"width":12,"height":6,"properties":{"title":"Request rate","region":"$AWS_REGION","stat":"Sum","period":60,"metrics":[["AWS/ApplicationELB","RequestCount","LoadBalancer","$ALB_DIM"]]}},
{"type":"metric","x":12,"y":0,"width":12,"height":6,"properties":{"title":"Errors (5xx)","region":"$AWS_REGION","stat":"Sum","period":60,"metrics":[["AWS/ApplicationELB","HTTPCode_Target_5XX_Count","LoadBalancer","$ALB_DIM"],["AWS/ApplicationELB","HTTPCode_ELB_5XX_Count","LoadBalancer","$ALB_DIM"]]}},
{"type":"metric","x":0,"y":6,"width":12,"height":6,"properties":{"title":"Latency p95 (s)","region":"$AWS_REGION","stat":"p95","period":60,"metrics":[["AWS/ApplicationELB","TargetResponseTime","LoadBalancer","$ALB_DIM"]]}},
{"type":"metric","x":12,"y":6,"width":12,"height":6,"properties":{"title":"CPU and memory (%)","region":"$AWS_REGION","stat":"Average","period":60,"metrics":[["AWS/EC2","CPUUtilization","AutoScalingGroupName","tracker-asg"],["Tracker","mem_used_percent","AutoScalingGroupName","tracker-asg"]]}},
{"type":"metric","x":0,"y":12,"width":12,"height":6,"properties":{"title":"Healthy and unhealthy targets (backend)","region":"$AWS_REGION","stat":"Average","period":60,"metrics":[["AWS/ApplicationELB","HealthyHostCount","TargetGroup","$TG_BE_DIM","LoadBalancer","$ALB_DIM"],["AWS/ApplicationELB","UnHealthyHostCount","TargetGroup","$TG_BE_DIM","LoadBalancer","$ALB_DIM"]]}},
{"type":"log","x":12,"y":12,"width":12,"height":6,"properties":{"title":"Recent backend errors","region":"$AWS_REGION","view":"table","query":"SOURCE '/tracker/backend' | fields @timestamp, @message | filter @message like /ERROR|Traceback/ | sort @timestamp desc | limit 20"}}
]}
EOF
aws cloudwatch put-dashboard --dashboard-name tracker --dashboard-body file://dash.json
```
Replace `YOUR_EMAIL_HERE`. Section 15 has an extended dashboard with latency and memory. If the memory line in the dashboard stays empty, open CloudWatch, Metrics, the `Tracker` namespace and check which dimensions the agent published, then adjust that one widget. Logs: each container writes to `/tracker/backend` and `/tracker/frontend`, one stream per instance, via the Docker `awslogs` driver.

## 10. GitHub settings and the first deploy
Repository, Settings, Secrets and variables, Actions:
- **Variables:** `AWS_REGION` = `ap-southeast-2`; `AWS_CI_ROLE_ARN` and `AWS_DEPLOY_ROLE_ARN` = the two ARNs printed at the end of step 5; `ASG_NAME` = `tracker-asg`; `ALB_URL` = `http://` followed by the `$ALB_DNS` value (run `echo http://$ALB_DNS`).
- **Secrets:** `SONAR_TOKEN` and `SNYK_TOKEN`.
- Branch protection on `main`: the `protect-main` ruleset with every CI job as a required status check (see the README, Branching strategy). Required check names must match the job names exactly, for example `5. Dockerfile lint (Hadolint) (backend)`.

Then put all the new files on a feature branch, open a PR (a teammate reviews it), wait for all CI jobs to go green and merge. The `cd` workflow starts on its own: it pushes `v1.0.N` and the commit SHA to ECR, `deploy.sh` writes the SSM parameters and brings the ASG up to 2 instances, waits for the ALB to see them healthy, runs the smoke test and prints "SMOKE TEST PASSED". Allow 8 to 12 minutes for the first run. Open `http://$ALB_DNS` and register a user. If the pipeline stalls, see Troubleshooting below.

## 11. Saving money
Not testing: `aws autoscaling update-auto-scaling-group --auto-scaling-group-name tracker-asg --min-size 0 --desired-capacity 0`. The next merge or manual run of the `rollback` workflow brings it back to 2 automatically. Keep the stack alive until grading is finished, as the brief says, and take your screenshots before scaling down. The NAT gateway and RDS keep costing while idle; the budget alert from step 1 is your safety net.

## 12. The demonstrations the brief asks for
**Session Manager** (instead of SSH): EC2 console, select an instance, Connect, Session Manager tab. Or `aws ssm start-session --target INSTANCE_ID`.

**a) Failure tolerance.** In one terminal run `while true; do curl -s -o /dev/null -w "%{http_code}\n" http://$ALB_DNS/api/health; sleep 1; done`. In another: `aws ec2 terminate-instances --instance-ids INSTANCE_ID` (pick one from the EC2 console). The loop keeps printing 200 apart from a few failed requests while the load balancer removes the dead target (we saw four: two 502 and two 504); the other zone serves and the ASG launches a replacement. Screenshots: the curl loop, EC2 list showing instances in two zones, Auto Scaling, Activity history.

**b) Scale out and in.** From a machine with Apache Bench (on Amazon Linux: `sudo dnf install -y httpd-tools`): `scripts/loadtest.sh http://$ALB_DNS 900 200`. Watch CPU climb past 40% and the ASG add instances (max 4). Stop the test, wait about 15 minutes and show scale-in. Screenshots: CloudWatch dashboard during the test, ASG Activity history with launches and terminations, instance count graph.

**c) Commit to live.** Change visible text in the frontend, PR, review, merge. Show the Actions run with all 12 stages, the new `v1.0.N` tag in ECR (two tags per image: SHA and version), and the change live in the browser.

**d) Automatic rollback.** On a branch change `<div id="root">` in `frontend/index.html` to `<div id="app">` (a break that unit tests and scanners do not catch). Merge. The smoke test sees no `id="root"`, `deploy.sh` re-deploys the previous tag and the `cd` run is red (we saw `SMOKE TEST FAILED: frontend index.html has no #root`, `Rolling back to v1.0.52`). Screenshot the log lines "Rolling back to ..." and the site working on the old version. Then revert the change.

**e) Manual rollback.** Actions, rollback, Run workflow, enter an older tag (for example `v1.0.41`).

**f) Deliberate failure, alarm, post-incident note.** Run `aws autoscaling suspend-processes --auto-scaling-group-name tracker-asg --scaling-processes ReplaceUnhealthy`. On one instance (Session Manager) run `docker stop $(docker ps -q --filter name=backend)`. Within a couple of minutes the target group shows one unhealthy target, the `tracker-unhealthy-hosts` alarm goes red and an email arrives (screenshot both). Diagnose: target group health reason, `docker ps -a`, the CloudWatch log stream of that instance. Fix: `docker start` the container (or terminate the instance and let the ASG replace it). Then `aws autoscaling resume-processes --auto-scaling-group-name tracker-asg --scaling-processes ReplaceUnhealthy`. Post-incident note (3 to 5 lines for the report): what happened, how detected (alarm and email), root cause, fix, what prevents it (ASG health replacement was only paused for the demo).

**g) A security stage blocking a PR.** Branch, add a fake line such as `AWS_SECRET=AKIAIOSFODNN7EXAMPLE1234567890abcdef` to a file, open a PR: the Gitleaks job fails and the merge button is blocked. Screenshot it. Then remove the line, but note the secret stays in the commit history, so create the demo on a throwaway branch and close that PR without merging (the brief deducts marks for secrets in the repository history, and Gitleaks scans history, so never merge this branch). Another safe way is a deliberately vulnerable dependency version for Snyk or Trivy.

## 13. Troubleshooting
- Instance never becomes healthy: Session Manager into it, `sudo tail -n 80 /var/log/tracker-bootstrap.log`, `sudo docker ps -a`, `sudo docker compose --project-directory /opt/tracker --env-file /opt/tracker/compose.env -f /opt/tracker/docker-compose.yml logs`.
- "no basic auth credentials" or "access denied" on pull: the instance role policy or the ECR login step.
- Backend exits right away: check the two SecureString parameters (`aws ssm get-parameter --with-decryption`) and that the DB security group allows `app-sg`.
- `cd` says role cannot be assumed: the OIDC `sub` in `gh-trust.json` must be exactly `repo:OWNER/REPO:ref:refs/heads/main`.

## 14. Tear down everything
See the **Tear everything down** section of the [README](../README.md#tear-everything-down). Run it only when grading is finished.

## 15. Dashboard widgets (as deployed) and how to extend them

The deployed `tracker` dashboard has these widgets: ASG CPU %, ALB request count, healthy and unhealthy backend targets, target 5xx errors, and instances in service. The brief also lists **latency** and **memory**. To add them, put this dashboard body into `dash.json` (it keeps the widgets above and adds p95 latency and the memory metric published by the CloudWatch agent in the `Tracker` namespace) and run `aws cloudwatch put-dashboard --dashboard-name tracker --dashboard-body file://dash.json`:

```bash
ALB_DIM=${ALB_ARN#*loadbalancer/}
TG_BE_DIM=$(echo $TG_BE | cut -d: -f6)
cat > dash.json <<EOF
{"widgets":[
{"type":"metric","x":0,"y":0,"width":12,"height":6,"properties":{"title":"ASG CPU % and memory %","region":"$AWS_REGION","stat":"Average","period":60,"metrics":[["AWS/EC2","CPUUtilization","AutoScalingGroupName","tracker-asg"],["Tracker","mem_used_percent","AutoScalingGroupName","tracker-asg"]]}},
{"type":"metric","x":12,"y":0,"width":12,"height":6,"properties":{"title":"ALB requests","region":"$AWS_REGION","stat":"Sum","period":60,"metrics":[["AWS/ApplicationELB","RequestCount","LoadBalancer","$ALB_DIM"]]}},
{"type":"metric","x":0,"y":6,"width":12,"height":6,"properties":{"title":"Latency p95 (s)","region":"$AWS_REGION","stat":"p95","period":60,"metrics":[["AWS/ApplicationELB","TargetResponseTime","LoadBalancer","$ALB_DIM"]]}},
{"type":"metric","x":12,"y":6,"width":12,"height":6,"properties":{"title":"5xx errors","region":"$AWS_REGION","stat":"Sum","period":60,"metrics":[["AWS/ApplicationELB","HTTPCode_Target_5XX_Count","LoadBalancer","$ALB_DIM"],["AWS/ApplicationELB","HTTPCode_ELB_5XX_Count","LoadBalancer","$ALB_DIM"]]}},
{"type":"metric","x":0,"y":12,"width":12,"height":6,"properties":{"title":"Healthy / unhealthy backend targets","region":"$AWS_REGION","stat":"Average","period":60,"metrics":[["AWS/ApplicationELB","HealthyHostCount","TargetGroup","$TG_BE_DIM","LoadBalancer","$ALB_DIM"],["AWS/ApplicationELB","UnHealthyHostCount","TargetGroup","$TG_BE_DIM","LoadBalancer","$ALB_DIM"]]}},
{"type":"metric","x":12,"y":12,"width":12,"height":6,"properties":{"title":"ASG instances in service","region":"$AWS_REGION","stat":"Average","period":60,"metrics":[["AWS/AutoScaling","GroupInServiceInstances","AutoScalingGroupName","tracker-asg"]]}}
]}
EOF
```

If the memory line stays empty, open CloudWatch, Metrics, the `Tracker` namespace and check which dimensions the agent published, then adjust that one widget.
