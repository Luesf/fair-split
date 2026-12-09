import { describe, expect, it } from 'vitest'

import { scaledSize } from './image'

describe('scaledSize', () => {
  it('shrinks the long edge to 1500 px and keeps the shape', () => {
    expect(scaledSize(3000, 4000)).toEqual({ width: 1125, height: 1500 })
    expect(scaledSize(4032, 3024)).toEqual({ width: 1500, height: 1125 })
  })

  it('never enlarges a small photo', () => {
    expect(scaledSize(800, 600)).toEqual({ width: 800, height: 600 })
  })
})
