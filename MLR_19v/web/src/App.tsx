import { useTranslation } from 'react-i18next'
import type { Model } from '@/engine'
import { useSession } from '@/state/session'
import { Shell } from '@/ui/shell'

export function App({ model }: { model: Model }) {
  useTranslation()
  const session = useSession(model)
  return <Shell s={session}/>
}
