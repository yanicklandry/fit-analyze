/**
 * Tests for the daily dashboard redirect component
 * Tests redirection to today's date
 */

import { render, screen } from '@testing-library/react'
import { useRouter } from 'next/navigation'
import DailyDashboardRedirect from '../page'

// Mock the useRouter hook
const mockReplace = jest.fn()
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    replace: mockReplace,
  }),
}))

// Mock dayjs to return consistent date
jest.mock('dayjs', () => {
  const originalDayjs = jest.requireActual('dayjs')
  const mockDayjs = () => ({
    format: (format: string) => {
      switch (format) {
        case 'YYYY': return '2025'
        case 'MM': return '08'
        case 'DD': return '21'
        default: return '2025-08-21'
      }
    }
  })
  return { __esModule: true, default: mockDayjs }
})

describe('DailyDashboardRedirect', () => {
  beforeEach(() => {
    mockReplace.mockClear()
  })

  it('redirects to today\'s date URL structure', () => {
    render(<DailyDashboardRedirect />)
    
    expect(mockReplace).toHaveBeenCalledWith('/daily/2025/08/21')
  })

  it('renders null (no visible content)', () => {
    const { container } = render(<DailyDashboardRedirect />)
    
    expect(container.firstChild).toBeNull()
  })

  it('calls router replace exactly once', () => {
    render(<DailyDashboardRedirect />)
    
    expect(mockReplace).toHaveBeenCalledTimes(1)
  })
})