interface NamedPerson {
  first_name: string
  last_name: string
  email: string
}

export function formatName(person: NamedPerson): string {
  return `${person.first_name} ${person.last_name}`.trim() || person.email
}

export function formatInitials(person: NamedPerson): string {
  const initials = [person.first_name, person.last_name]
    .map((part) => part.trim().charAt(0))
    .join('')
  return (initials || person.email.charAt(0)).toUpperCase()
}
