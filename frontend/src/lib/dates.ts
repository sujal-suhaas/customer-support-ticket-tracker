const dateTimeFormatter = new Intl.DateTimeFormat(undefined, {
  dateStyle: 'medium',
  timeStyle: 'short',
})

export function formatLocalDateTime(value: string): string {
  return dateTimeFormatter.format(new Date(value))
}
