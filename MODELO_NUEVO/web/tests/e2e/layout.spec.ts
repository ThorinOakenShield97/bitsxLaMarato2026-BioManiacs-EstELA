import { test, expect } from '@playwright/test'
import es from '../../src/i18n/es.json' with {type:'json'}
import demo from '../../model/demo/pacientes_demo.json' with {type:'json'}

for (const [width,height] of [[360,800],[768,1024],[1440,900]]) {
  test('adaptación · ' + width, async ({page}) => {
    await page.setViewportSize({width,height})
    await page.goto('/')
    await page.locator('h1').waitFor()
    const inspect = async (label:string) => {
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))))
      const issues = await page.evaluate(() => {
        const bad: string[] = []
        for (const el of document.querySelectorAll('html,body,header,main,footer,.card,.chart,.stack,.columns,.fields,.report')) {
          if (el.scrollWidth > el.clientWidth + 1) bad.push(el.tagName+'.'+el.className+' overflow '+(el.scrollWidth-el.clientWidth))
        }
        for (const el of document.querySelectorAll('table,.recharts-wrapper,svg.pictogram')) {
          const box = el.getBoundingClientRect()
          if (box.width && box.right > innerWidth+1 && !el.closest('.scroll')) bad.push(el.tagName+' outside')
        }
        return bad
      })
      expect.soft(issues,label).toEqual([])
    }
    const go = async (key: keyof typeof es.pages) => {
      const nav = page.getByRole('navigation')
      if (!await nav.isVisible()) await page.getByRole('button',{name:es.nav}).click()
      await nav.getByText(es.pages[key],{exact:true}).click()
      await expect(page.locator('h1')).toHaveText(es.pages[key])
      await inspect(key)
    }
    await inspect('inicio')
    await go('formulario')
    await go('demo')
    await page.getByRole('button',{name:demo.pacientes[1].descripcion}).click()
    await page.getByRole('button',{name:es.center.original}).click()
    await page.getByRole('button',{name:es.center.example}).click()
    await inspect('perfil')
    await go('prediccion')
    await page.getByLabel(es.decision.research).check()
    await inspect('investigación')
    for (const key of ['decision','calidad','familia','evolucion','cambios','comparacion','informe','cientifico'] as const) await go(key)
    for (const key of ['external','performance','groups','ablation','voice','death','next','lizio'] as const) {
      await page.getByRole('button',{name:es.science[key],exact:true}).click()
      await inspect(key)
    }
  })
}
