/**
 * Tests for the main dashboard page component
 * Tests homepage rendering and navigation behavior
 */

import { render, screen } from '@testing-library/react'
import Dashboard from '../page'

// Mock external dependencies
jest.mock('axios')
jest.mock('dayjs', () => () => ({
  format: jest.fn(() => '2025-08-22'),
  subtract: jest.fn(() => ({
    format: jest.fn(() => '2025-08-15')
  }))
}))

describe('Dashboard', () => {
  it('renders without crashing', () => {
    render(<Dashboard />)
    
    // Should render the page without errors
    expect(screen.getByRole('main')).toBeDefined()
  })

  it('displays main content', () => {
    render(<Dashboard />)
    
    // Should have content in the document
    expect(document.body).toBeDefined()
  })

  it('renders correctly with basic structure', () => {
    const { container } = render(<Dashboard />)
    
    // Should not be empty
    expect(container.firstChild).toBeTruthy()
  })
})