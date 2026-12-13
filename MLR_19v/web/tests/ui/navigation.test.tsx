// @vitest-environment jsdom
import { expect, test } from 'vitest'
import { render, screen, fireEvent, within } from '@testing-library/react'
import '@/i18n'
import { App } from '@/App'
import { model } from '../engine/fixtures'

test('navega a la demo y mantiene visible el aviso del prototipo', async () => {
  render(<App model={model}/>)
  fireEvent.click(within(screen.getByRole('navigation')).getByRole('link', { name: 'Modo demostración' }))
  await screen.findByRole('heading', { name: 'Modo demostración' })
  expect(screen.getByRole('contentinfo').textContent).toContain('Prototipo de investigación')
})
