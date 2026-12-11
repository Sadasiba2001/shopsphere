import { useState } from 'react'

import { Button } from '../../components/ui/Button'
import type { Role } from '../../types'
import { DeleteAccountDialog } from './DeleteAccountDialog'

interface DeleteAccountSectionProps {
  role: Role
  onDeleted: (message: string) => void
}

export function DeleteAccountSection({ role, onDeleted }: DeleteAccountSectionProps) {
  const [dialogOpen, setDialogOpen] = useState(false)

  return (
    <section className="card">
      <div className="card-header">
        <div>
          <h2 className="card-title">Delete account</h2>
          <p className="helper-text">
            {role === 'SELLER'
              ? "Close your shop and permanently delete your account. This can't be undone."
              : "Permanently delete your account. This can't be undone."}
          </p>
        </div>
        <Button variant="danger" onClick={() => setDialogOpen(true)}>
          Delete account
        </Button>
      </div>
      {dialogOpen && <DeleteAccountDialog role={role} onDeleted={onDeleted} onClose={() => setDialogOpen(false)} />}
    </section>
  )
}
