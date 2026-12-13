import { test, expect } from '@playwright/test'
import ca from '../../src/i18n/ca.json' with { type: 'json' }
import es from '../../src/i18n/es.json' with { type: 'json' }
import demo from '../../model/demo/pacientes_demo.json' with { type: 'json' }

for (const lang of ['es','ca'] as const) {
  test('recorrido P1 ' + lang, async ({ page }) => {
    const errors: string[] = []
    page.on('console', msg => { if (['error','warning'].includes(msg.type())) errors.push(msg.text()) })
    page.on('pageerror', e => errors.push(e.message))
    await page.goto('/#demo')
    await page.getByRole('button', { name:demo.pacientes[1].descripcion }).click()
    await page.context().setOffline(true)
    const t = lang === 'ca' ? ca : es
    await page.getByRole('button',{name:t.languages[lang]}).click()
    await expect(page.locator('html')).toHaveAttribute('lang',lang)
    const nav = page.getByRole('navigation')
    const go = async (key: keyof typeof es.pages) => {
      await nav.getByRole('link',{ name:t.pages[key], exact:true }).click()
      await expect(page.locator('h1')).toHaveText(t.pages[key])
    }
    await go('cambios')
    await expect(page.getByText(t.change.note)).toBeVisible()
    await page.getByLabel(t.change.from).selectOption({index:1})
    await go('comparacion')
    const original = await page.locator('tbody').innerText()
    await page.getByRole('slider').first().press('End')
    await expect(page.locator('tbody')).not.toHaveText(original)
    await page.locator('section').getByRole('button',{ name:t.general.reset }).click()
    expect(await page.locator('tbody').innerText()).toBe(original)
    await go('cientifico')
    for (const section of ['flow','performance','external','groups','lizio','ablation','death','voice','next','refs'] as const) {
      await page.getByRole('button',{ name:t.science[section], exact:true }).click()
      await expect(page.getByRole('heading',{ name:t.science[section],exact:true })).toBeVisible()
      if (section === 'external') {
        await expect(page.getByText(t.science.recal)).toBeVisible()
        await page.getByRole('combobox', { name:t.science.analysis }).selectOption('secundario')
        await page.getByRole('combobox',{name:t.science.centers}).selectOption({index:1})
        await page.locator('summary').first().click()
      }
    }
    await expect(nav.getByText(t.pages.decision)).toHaveCount(0)
    await go('prediccion')
    await page.getByLabel(t.decision.research).check()
    await go('decision')
    await page.getByLabel(t.decision.select).selectOption({index:1})
    await page.locator('main .section-tab').first().click()
    await expect(page.locator('main > div > section:last-child table:last-of-type').last().locator('tbody tr')).toHaveCount(2)
    await go('informe')
    await expect(page.getByText(t.science.recal)).toBeVisible()
    await expect(page.locator('article .pictogram')).toHaveCount(2)
    await page.emulateMedia({media:'print'})
    await expect(nav).toBeHidden()
    await expect(page.locator('article')).toBeVisible()
    if (lang === 'ca') await expect(page.locator('article').getByText(ca.review)).toBeVisible()
    const pdf = await page.pdf({ preferCSSPageSize:true, printBackground:true })
    expect(pdf.toString('ascii',0,4)).toBe('%PDF')
    expect(errors).toEqual([])
  })
}

test('la vista de investigación no se abre directamente', async ({page}) => {
  await page.goto('/#decision')
  await expect(page.locator('main a')).toHaveText(es.pages.prediccion)
  await expect(page.locator('table')).toHaveCount(0)
})

test('una visita no permite comparaciones longitudinales y el idioma conserva los campos', async ({page}) => {
  await page.goto('/#demo')
  await page.getByRole('button',{name:demo.pacientes.find(p => p.registros.length === 1)!.descripcion}).click()
  const nav = page.getByRole('navigation')
  await nav.getByText(es.pages.cambios).click()
  await expect(page.getByText(es.change.need)).toBeVisible()
  await expect(page.locator('table')).toHaveCount(0)
  await page.getByRole('button',{name:es.general.exit}).click()
  const age = page.locator('[name=age]')
  const value = String(demo.pacientes[0].edad)
  await age.fill(value)
  await page.getByRole('button',{name:es.form.save}).click()
  await expect(page.getByText(es.form.invalid)).toBeVisible()
  await page.getByRole('button',{name:ca.languages.ca}).click()
  await expect(page.getByText(ca.form.invalid)).toBeVisible()
  await expect(page.getByText(ca.errors.required).first()).toBeVisible()
  await expect(age).toHaveValue(value)
  await expect(page.getByText(ca.review)).toBeVisible()
})
