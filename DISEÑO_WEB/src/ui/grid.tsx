import { useState, type ReactNode } from 'react'
import { text, exported } from '@/i18n/localized'
import { number } from '@/domain/display'

export function Grid({ headers, rows, filter = false }: { headers: string[]; rows: ReactNode[][]; filter?: boolean }) {
  const [query, set] = useState('')
  const localized = rows.map(row => row.map(x => typeof x === "string" ? exported(x) : x))
  const visible = filter ? localized.filter(r => r.join(' ').toLowerCase().includes(query.toLowerCase())) : localized
  return <>
    {filter && <label className="field">{text.science.filter}<input type="search" value={query} onChange={e => set(e.target.value)}/></label>}
    <div className="scroll" tabIndex={0} role="region" aria-label={text.access.data}><table>
      <thead><tr>{headers.map((h,i) => <th scope="col" key={i}>{h}</th>)}</tr></thead>
      <tbody>{visible.map((row,i) => <tr key={i}>{row.map((cell,j) =>
        <td key={j}>{typeof cell === 'number' ? number(cell) : cell ?? '—'}</td>)}</tr>)}</tbody>
    </table>{!visible.length && <p>{text.science.noRows}</p>}</div>
  </>
}
