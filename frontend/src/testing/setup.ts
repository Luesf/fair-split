// Adds DOM matchers such as toBeInTheDocument() to Vitest's expect,
// and resets the DOM, storage and fakes after each test.
import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach, vi } from 'vitest'

afterEach(() => {
  cleanup()
  localStorage.clear()
  vi.unstubAllGlobals()
})
