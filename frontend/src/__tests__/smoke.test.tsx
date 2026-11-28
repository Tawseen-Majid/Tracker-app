import { features } from '../app/features'

// Skeleton smoke test. TODO(everyone, last merger): restore the full walkthrough
// (login redirect, projects -> tickets -> ticket detail, board with slots) from the
// original design once all five features are implemented.
describe('app shell', () => {
  it('discovers every feature', () => {
    expect(features).toHaveLength(5)
  })
})
