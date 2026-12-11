export function ColorSwatch({ swatch }: { swatch: string | null }) {
  return (
    <span
      className={swatch ? 'color-swatch' : 'color-swatch is-multicolour'}
      style={swatch ? { backgroundColor: swatch } : undefined}
      aria-hidden="true"
    />
  )
}
