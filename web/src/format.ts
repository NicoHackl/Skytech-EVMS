/** Zeitpunkt für Menschen: TT.MM.JJJJ hh:mm in Berliner Zeit, ohne Zonenangabe. */
export function fmtZeit(iso: string | null | undefined): string {
  if (!iso) return '–'
  const moment = new Date(iso)
  if (Number.isNaN(moment.getTime())) return '–'
  const parts = new Intl.DateTimeFormat('de-DE', {
    timeZone: 'Europe/Berlin', day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit',
  }).formatToParts(moment)
  const part = (type: string) => parts.find((p) => p.type === type)?.value ?? ''
  return `${part('day')}.${part('month')}.${part('year')} ${part('hour')}:${part('minute')}`
}
