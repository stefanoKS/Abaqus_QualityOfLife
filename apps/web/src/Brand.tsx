import logo from '../assets/Abaqus-Lite.svg'

export function BrandMark({ size = 40 }: { size?: number }) {
  return <img className="brand-mark" src={logo} width={size} height={size} alt="" />
}

export function BrandLockup({ compact = false }: { compact?: boolean }) {
  return (
    <span className="brand-lockup">
      <BrandMark size={compact ? 30 : 38} />
      <span className="brand-divider" aria-hidden="true" />
      {!compact && <span className="brand-wordmark">Abaqus-Lite</span>}
    </span>
  )
}

export default BrandLockup
