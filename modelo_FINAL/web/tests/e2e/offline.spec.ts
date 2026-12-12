import { test, expect } from '@playwright/test'
import es from '../../src/i18n/es.json' with {type:'json'}
import ca from '../../src/i18n/ca.json' with {type:'json'}
import demo from '../../model/demo/pacientes_demo.json' with {type:'json'}
import rejected from '../../model/perfiles_centro/ejemplos_rechazo.json' with {type:'json'}

test('Jordi · recalibración local, rechazo, idioma y cero peticiones en ejecución', async ({page,context,baseURL}) => {
  const requests: string[] = []
  const errors: string[] = []
  let running = false
  context.on('request', r => {
    if (running || new URL(r.url()).origin !== baseURL) requests.push(r.url())
  })
  page.on('websocket', ws => requests.push(ws.url()))
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => { if (['error','warning'].includes(m.type())) errors.push(m.text()) })
  await page.goto('/#demo')
  const patient = demo.pacientes.find(p => p.id === 'demo_espinal_vc')!
  const jordi = page.getByRole('button',{name:patient.descripcion})
  await expect(jordi).toBeVisible()
  running = true
  await context.setOffline(true)
  await jordi.click()
  const go = async (label:string) => {
    await page.getByRole('navigation').getByText(label,{exact:true}).click()
    await expect(page.locator('h1')).toHaveText(label)
  }
  await go(es.pages.cambios)
  await expect(page.getByText(es.change.note)).toBeVisible()
  await go(es.pages.familia)
  await expect(page.locator('.pictogram use')).toHaveCount(200)
  await go(es.pages.prediccion)
  const original = await page.locator('.metric').innerText()
  await page.getByLabel(es.decision.research).check()
  const picker = page.locator('.profile-button')
  const dialog = page.getByRole('dialog')
  await picker.click()
  const file = dialog.locator('input[type=file]')
  for (const c of rejected.casos) {
    await file.setInputFiles({ name:'perfil.json', mimeType:'application/json',buffer:Buffer.from(JSON.stringify(c.perfil)) })
    await expect(dialog.getByRole('alert')).toContainText(c.texto_referencia_es)
    await expect(picker).toHaveText(es.center.original)
  }
  await file.setInputFiles('model/perfiles_centro/ejemplo_sintetico.json')
  await expect(picker).toContainText(es.center.active)
  await expect(page.locator('.metric')).not.toHaveText(original)
  await expect(page.getByText(es.center.compare)).toBeVisible()
  await page.getByRole('button',{name:ca.languages.ca}).click()
  await expect(picker).toContainText(ca.center.synthetic)
  await expect(page.getByText(ca.center.compare)).toBeVisible()
  await go(ca.pages.informe)
  await expect(page.locator('article')).toContainText(ca.center.active)
  await go(ca.pages.cientifico)
  await page.getByRole('button',{name:ca.science.external}).click()
  await expect(page.getByText(ca.center.impact,{exact:false})).toBeVisible()
  await picker.click()
  await dialog.getByRole('button',{name:ca.center.restore}).click()
  await go(ca.pages.prediccion)
  await expect(page.locator('.metric')).toHaveText(original)
  await expect(page.getByText(ca.center.compare)).toHaveCount(0)
  await picker.click()
  await dialog.getByRole('button',{name:ca.center.example}).click()
  await expect(picker).toContainText(ca.center.synthetic)
  await page.getByRole('button',{name:ca.general.reset}).click()
  await expect(picker).toHaveText(ca.center.original)
  await expect(page.locator('h1')).toHaveText(ca.pages.demo)
  expect(requests).toEqual([])
  expect(errors).toEqual([])
})
