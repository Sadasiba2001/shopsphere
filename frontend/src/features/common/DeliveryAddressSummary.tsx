import type { DeliveryAddress } from '../../types'
import { addressLines } from '../customer/account/addressRules'

export function DeliveryAddressSummary({ address }: { address: DeliveryAddress }) {
  return (
    <div className="address-summary">
      <span className="cell-primary">{address.full_name}</span>
      <address className="address-lines">
        {addressLines(address).map((line) => (
          <span key={line}>{line}</span>
        ))}
        <span>Phone {address.phone}</span>
      </address>
    </div>
  )
}
