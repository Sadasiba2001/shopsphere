import { useState, type KeyboardEvent } from 'react'

import { FilterChip } from '../../../components/common/FilterChip'
import { Button } from '../../../components/ui/Button'
import { Input } from '../../../components/ui/Input'
import { errorMessage } from '../../../services/api'
import type { NamedRecord } from '../../../types'

interface ScopePickerProps {
  label: string
  selected: NamedRecord[]
  search: (text: string) => Promise<NamedRecord[]>
  onChange: (selected: NamedRecord[]) => void
}

export function ScopePicker({ label, selected, search, onChange }: ScopePickerProps) {
  const [text, setText] = useState('')
  const [results, setResults] = useState<NamedRecord[] | null>(null)
  const [searching, setSearching] = useState(false)
  const [failure, setFailure] = useState<string | undefined>()

  const runSearch = async () => {
    setSearching(true)
    setFailure(undefined)
    try {
      setResults(await search(text.trim()))
    } catch (error) {
      setFailure(errorMessage(error))
    } finally {
      setSearching(false)
    }
  }

  const handleKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'Enter') {
      event.preventDefault()
      runSearch()
    }
  }

  const options = results?.filter((option) => !selected.some((record) => record.id === option.id))

  return (
    <div className="stack stack-sm">
      <div className="scope-search">
        <Input
          label={label}
          value={text}
          error={failure}
          maxLength={100}
          placeholder="Search by name"
          onChange={(event) => setText(event.target.value)}
          onKeyDown={handleKeyDown}
        />
        <Button variant="secondary" loading={searching} onClick={runSearch} aria-label={`Search ${label.toLowerCase()}`}>
          Search
        </Button>
      </div>
      {options && options.length === 0 && <p className="text-muted">Nothing else found.</p>}
      {options && options.length > 0 && (
        <div className="filter-chips">
          {options.map((option) => (
            <Button
              key={option.id}
              variant="secondary"
              onClick={() => onChange([...selected, { id: option.id, name: option.name }])}
              aria-label={`Add ${option.name}`}
            >
              + {option.name}
            </Button>
          ))}
        </div>
      )}
      {selected.length > 0 && (
        <div className="filter-chips">
          {selected.map((record) => (
            <FilterChip
              key={record.id}
              label={record.name}
              onClear={() => onChange(selected.filter((other) => other.id !== record.id))}
            />
          ))}
        </div>
      )}
    </div>
  )
}
