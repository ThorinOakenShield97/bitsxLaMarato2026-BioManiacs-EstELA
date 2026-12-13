import { test, expect } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'
import es from '../../src/i18n/es.json' with { type: 'json' }
import demo from '../../model/demo/pacientes_demo.json' with { type: 'json' }

test('axe · pantallas principales y selector de perfil', async ({page}) => {
  test.setTimeout(90000)
  const audit = async (name:string) => {
    const {violations} = await new AxeBuilder({page})
      .withTags(['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']).analyze()
    expect.soft(violations.map(v => [v.id,v.nodes.slice(0,2).map(n=>n.target)]),name).toEqual([])
  }
  await page.goto('/')
  await page.locator('h1').waitFor()
  await audit('inicio')
  const go = async (key: keyof typeof es.pages) => {
    await page.getByRole('navigation').getByText(es.pages[key],{exact:true}).click()
    await expect(page.locator('h1')).toHaveText(es.pages[key])
  }
  await go('formulario')
  await audit('formulario')
  await go('demo')
  await page.getByRole('button',{name:demo.pacientes[1].descripcion}).click()
  await audit('demo')
  await page.getByRole('button',{name:es.center.original}).click()
  await audit('perfil')
  await page.keyboard.press('Escape')
  for (const id of ['calidad','prediccion','familia','evolucion','cambios','comparacion','cientifico','decision','informe'] as const) {
    await go(id)
    if (id === 'prediccion') await page.getByLabel(es.decision.research).check()
    if (id === 'cientifico') await page.getByRole('button',{name:es.science.external}).click()
    await audit(id)
  }
})

test('teclado · salto, menú móvil, selección, diálogo y retorno del foco', async ({page}) => {
  await page.setViewportSize({width:360,height:800})
  await page.goto('/')
  await page.locator('h1').waitFor()
  const key = (k:string) => page.keyboard.press(k)
  await key('Tab')
  await expect(page.getByText(es.skip)).toBeFocused()
  await key('Enter')
  await expect(page.locator('main')).toBeFocused()
  const menu = page.getByRole('button',{name:es.nav})
  await menu.focus()
  await key('Enter')
  await expect(page.locator('nav a').first()).toBeFocused()
  await key('Escape')
  await expect(menu).toBeFocused()
  await key('Tab')
  await key('Enter')
  await expect(page.getByRole('dialog')).toBeVisible()
  await key('Escape')
  await expect(page.getByRole('button',{name:es.center.original})).toBeFocused()
  await key('Shift+Tab')
  await key('Enter')
  await key('Tab')
  await key('Enter')
  await expect(page.locator('main')).toBeFocused()
  await expect(page.locator('h1')).toHaveText(es.pages.formulario)
})
