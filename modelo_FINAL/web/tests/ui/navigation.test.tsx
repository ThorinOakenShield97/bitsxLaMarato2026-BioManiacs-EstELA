// @vitest-environment jsdom
import { expect, test } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import '@/i18n'
import { App } from '@/App'

test('navega y cambia el idioma sin perder la página', async () => {
  render(<App />)
  expect(screen.getAllByRole('link')).toHaveLength(12)
  fireEvent.click(screen.getByRole('link', { name: 'Cambios entre visitas' }))
  await screen.findByRole('heading', { name: 'Cambios entre visitas' })
  fireEvent.click(screen.getByRole('button', { name: 'Català' }))
  await screen.findByRole('heading', { name: 'Canvis entre visites' })
  expect(document.documentElement.lang).toBe('ca')
  expect(screen.getByRole('contentinfo').textContent).toContain('Prototip de recerca')
})
