import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach } from 'vitest'

// Auto-cleanup only works with global test APIs, so unmount rendered components explicitly.
afterEach(() => cleanup())
