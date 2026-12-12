// Cada hoja se compara una sola vez. Las claves, longitudes y tipos son exactos.
export class Comparison {
  count = 0
  maximum = 0
  location = ''

  check(actual: unknown, expected: unknown, path: string) {
    if (typeof expected === 'number' && typeof actual === 'number') {
      const error = Math.abs(actual - expected)
      this.count++
      if (error > this.maximum) {
        this.maximum = error
        this.location = path
      }
      if (error <= 1e-9) return
    } else if (Array.isArray(expected) && Array.isArray(actual) && actual.length === expected.length) {
      expected.forEach((v, i) => this.check(actual[i], v, path + '[' + i + ']'))
      return
    } else if (expected && actual && typeof expected === 'object' && typeof actual === 'object' &&
        !Array.isArray(expected) && !Array.isArray(actual)) {
      const keys = Object.keys(expected)
      if (keys.length === Object.keys(actual).length && keys.every(k => Object.hasOwn(actual, k))) {
        for (const k of keys) this.check(Reflect.get(actual, k), Reflect.get(expected, k), path + '.' + k)
        return
      }
      throw new Error(path + ': claves obtenidas ' + Object.keys(actual) + ', esperadas ' + keys)
    } else if (actual === expected) return
    throw new Error(path + ': obtenido ' + JSON.stringify(actual) + ', esperado ' + JSON.stringify(expected))
  }
}
