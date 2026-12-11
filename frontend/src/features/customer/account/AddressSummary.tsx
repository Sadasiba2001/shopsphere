import { Badge } from '../../../components/ui/Badge'
import type { Address } from '../../../types'
import { ADDRESS_TYPE_LABELS, addressLines } from './addressRules'

export function AddressSummary({ address, showBadges = true }: { address: Address; showBadges?: boolean }) {
  return (
    <div className="address-summary">
      <div className="address-summary-header">
        <span className="cell-primary">{address.full_name}</span>
        {showBadges && (
          <span className="address-badges">
            <Badge tone="neutral">{ADDRESS_TYPE_LABELS[address.address_type]}</Badge>
            {address.is_default && <Badge tone="info">Default</Badge>}
          </span>
        )}
      </div>
      <address className="address-lines">
        {addressLines(address).map((line) => (
          <span key={line}>{line}</span>
        ))}
        <span>Phone {address.phone}</span>
      </address>
    </div>
  )
}
