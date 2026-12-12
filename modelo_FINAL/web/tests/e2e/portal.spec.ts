import { test, expect, type Page } from '@playwright/test'
import demo from '../../model/demo/pacientes_demo.json' with { type: 'json' }
import es from '../../src/i18n/es.json' with { type: 'json' }
import { defaults } from '../../src/domain/display'

async function navigate(page: Page, name: string) {
  const menu = page.getByRole('navigation')
  if (!await menu.isVisible()) await page.getByRole('button', { name: es.nav }).click()
  await menu.getByRole('link', { name }).click()
  await expect(page.getByRole('heading', { name, exact: true })).toBeVisible()
}

for (const p of demo.pacientes) {
  test(p.id, async ({ page }) => {
    const errors: string[] = []
    page.on('console', msg => { if (['error','warning'].includes(msg.type())) errors.push(msg.text()) })
    page.on('pageerror', e => errors.push(e.message))
    await page.goto('/#demo')
    await page.getByRole('heading', { name: es.pages.demo }).waitFor({ timeout: 4000 })
    page.on('request', r => errors.push('Petición durante la sesión: ' + r.url()))
    await page.context().setOffline(true)
    await page.getByRole('button', { name: p.descripcion }).click()
    await expect(page.getByText(p.guion)).toBeVisible()
    const result = p.resultado_esperado_ultima_visita
    await navigate(page, es.pages.calidad)
    await expect(page.getByRole('heading', { name: es.general.warnings })).toHaveCount(p.registros.length)
    await navigate(page, es.pages.prediccion)
    if (typeof result === 'string') {
      await expect(page.getByRole('heading', { name: es.general.notApplicable })).toBeVisible()
    } else {
      await expect(page.locator('.recharts-line-curve').first()).toBeVisible()
      await expect(page.getByRole('heading', { name: es.pro.contrib })).toBeVisible()
      await page.getByText(es.pro.thresholds).click()
      await page.getByLabel(es.pro.high).fill('95')
      await page.getByRole('button', { name: es.pro.apply }).click()
    }
    await navigate(page, es.pages.familia)
    if (typeof result !== 'string') {
      await expect(page.getByRole('img', { name: es.family.chart })).toHaveCount(2)
      for (const svg of await page.locator('.pictogram').all()) await expect(svg.locator('use')).toHaveCount(100)
      await expect(page.getByText(es.family.action)).toHaveCount(
        result.p_respiracion_antes_o_a_la_vez_12m >= defaults.high / 100 ? 1 : 0)
      await expect(page.locator('.family')).not.toContainText(/\d[.,]\d/)
    } else await expect(page.locator('.pictogram')).toHaveCount(0)
    await navigate(page, es.pages.evolucion)
    await expect(page.locator('.chart')).toHaveCount(typeof result === 'string' ? 2 : 3)
    await page.getByRole('button', { name: es.general.reset }).click()
    await expect(page.getByRole('heading', { name: es.pages.demo })).toBeVisible()
    expect(errors).toEqual([])
  })
}

test('alta, edición, segunda visita y borrado en móvil', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/#formulario')
  const f = es.form
  const input = (name: string) => page.locator('[name="' + name + '"]')
  const save = () => page.getByRole('button', { name: f.save }).click()
  const patient = demo.pacientes[0]
  const first = patient.registros[0]
  if (!('vc' in first)) throw new Error('Falta capacidad vital en la primera demo')
  await input('date').fill('2026-01-01')
  await input('age').fill(String(patient.edad))
  await input('sex').selectOption(patient.sexo)
  await input('onset').selectOption(patient.inicio)
  for (const [key,value] of Object.entries(first.items)) await input('items.' + key).selectOption(String(value))
  await input('weight').fill(String(first.peso))
  await save()
  await expect(page.getByText(es.errors.unit)).toBeVisible()
  await input('unit').selectOption('kg')
  await save()
  await expect(page.getByText(es.general.derived)).toBeVisible()
  await page.getByRole('button', { name: f.edit }).click()
  await input('vc').fill(String(first.vc))
  await input('type').selectOption('FVC')
  await save()
  await page.getByRole('button', { name: f.add }).click()
  await input('date').fill('2026-02-01')
  await page.getByLabel(f.scores).check()
  await input('bulbar').fill('9')
  await input('respiratoria').fill('11')
  await input('total').fill('39')
  await save()
  await expect(page.getByRole('button', { name: f.edit })).toHaveCount(2)
  await navigate(page, es.pages.prediccion)
  await expect(page.getByText(es.pro.table)).toBeVisible()
  await navigate(page, es.pages.familia)
  await expect(page.locator('.pictogram')).toHaveCount(2)
  expect(await page.locator('main').evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true)
  await navigate(page, es.pages.formulario)
  page.once('dialog', d => d.accept())
  await page.getByRole('button', { name: f.delete }).first().click()
  await expect(input('age')).toHaveValue('')
  await save()
  await expect(page.getByText(es.errors.age)).toBeVisible()
  await page.getByRole('button', { name: f.cancel }).click()
  await expect(page.getByRole('button', { name: f.edit })).toHaveCount(2)
  page.once('dialog', d => d.accept())
  await page.getByRole('button', { name: f.delete }).last().click()
  await expect(page.getByRole('button', { name: f.edit })).toHaveCount(1)
})
