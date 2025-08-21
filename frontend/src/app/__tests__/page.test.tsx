/**
 * Tests for the main dashboard page component
 * Tests homepage rendering and navigation behavior
 */

import { render, screen } from '@testing-library/react'
import HomePage from '../page'

describe('HomePage', () => {
  it('renders without crashing', () => {
    render(<HomePage />)
    
    // Should render the page without errors
    expect(screen.getByTestId('layout')).toBeInTheDocument()
  })

  it('displays main content card', () => {
    render(<HomePage />)
    
    // Should have a main content card
    expect(screen.getByTestId('card')).toBeInTheDocument()
  })

  it('renders correctly with basic structure', () => {
    const { container } = render(<HomePage />)
    
    // Should not be empty
    expect(container.firstChild).toBeTruthy()
  })
})