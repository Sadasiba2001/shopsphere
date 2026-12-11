import { APP_NAME, LOGO_PATH } from '../../config/brand'

export function Logo() {
  return (
    <span className="logo">
      <img className="logo-mark" src={LOGO_PATH} alt="" width={32} height={32} />
      <span className="logo-text">{APP_NAME}</span>
    </span>
  )
}
