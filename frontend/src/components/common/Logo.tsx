import { Icon } from './Icon'

export function Logo() {
  return (
    <span className="logo">
      <span className="logo-mark">
        <Icon name="store" size={18} />
      </span>
      <span className="logo-text">ShopSphere</span>
    </span>
  )
}
