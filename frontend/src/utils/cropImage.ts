import { MIN_IMAGE_DIMENSION, RECOMMENDED_IMAGE_DIMENSION, type ImageDimensions } from './imageFile'

const EXPORT_QUALITY = 0.95
const MAX_CROP_ZOOM = 3
const EXTENSIONS: Record<string, string> = { 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp' }

export interface CropArea extends ImageDimensions {
  x: number
  y: number
}

export interface ImageSource extends ImageDimensions {
  url: string
  name: string
  type: string
}

export interface CroppedImage {
  file: File
  url: string
  side: number
}

function readAsDataUrl(file: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result))
    reader.onerror = () => reject(reader.error)
    reader.readAsDataURL(file)
  })
}

function loadImage(url: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const image = new Image()
    image.onload = () => resolve(image)
    image.onerror = () => reject(new Error('The image could not be decoded.'))
    image.src = url
  })
}

function exportCanvas(canvas: HTMLCanvasElement, type: string): Promise<Blob> {
  return new Promise((resolve, reject) => {
    canvas.toBlob(
      (blob) => (blob ? resolve(blob) : reject(new Error('The image could not be exported.'))),
      type,
      EXPORT_QUALITY,
    )
  })
}

export async function readImageSource(file: File): Promise<ImageSource> {
  const url = await readAsDataUrl(file)
  const image = await loadImage(url)
  return { url, name: file.name, type: file.type, width: image.naturalWidth, height: image.naturalHeight }
}

export function maxCropZoom({ width, height }: ImageDimensions): number {
  return Math.max(1, Math.min(MAX_CROP_ZOOM, Math.min(width, height) / MIN_IMAGE_DIMENSION))
}

export async function cropToSquare(source: ImageSource, area: CropArea): Promise<CroppedImage> {
  const image = await loadImage(source.url)
  const cropSide = Math.round(Math.min(area.width, area.height))
  const side = Math.min(cropSide, RECOMMENDED_IMAGE_DIMENSION)
  const canvas = document.createElement('canvas')
  canvas.width = side
  canvas.height = side
  const context = canvas.getContext('2d')
  if (!context) {
    throw new Error('The image could not be cropped.')
  }
  context.imageSmoothingQuality = 'high'
  context.drawImage(image, area.x, area.y, cropSide, cropSide, 0, 0, side, side)
  const blob = await exportCanvas(canvas, source.type === 'image/jpeg' ? 'image/jpeg' : 'image/webp')
  const name = `${source.name.replace(/\.[^.]+$/, '')}.${EXTENSIONS[blob.type]}`
  return { file: new File([blob], name, { type: blob.type }), url: await readAsDataUrl(blob), side }
}
