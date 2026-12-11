export const MAX_IMAGE_BYTES = 5 * 1024 * 1024
export const MIN_IMAGE_DIMENSION = 600
export const RECOMMENDED_IMAGE_DIMENSION = 1200
export const ACCEPTED_IMAGE_TYPES = '.jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp'
export const IMAGE_GUIDELINES = [
  `Recommended size: ${RECOMMENDED_IMAGE_DIMENSION} × ${RECOMMENDED_IMAGE_DIMENSION} px`,
  'Aspect ratio: 1:1',
  'Maximum file size: 5 MB',
  'Formats: JPG, JPEG, PNG, WebP',
]
const ALLOWED_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.webp']

export interface ImageDimensions {
  width: number
  height: number
}

export interface ImageSelection {
  file: File | null
  problem?: string
}

export const EMPTY_IMAGE_SELECTION: ImageSelection = { file: null }

export function imageSelectionError({ file, problem }: ImageSelection): string | undefined {
  return problem ?? (file ? undefined : 'Choose an image to upload.')
}

export function imageFileError(file: File): string | undefined {
  const name = file.name.toLowerCase()
  if (!ALLOWED_EXTENSIONS.some((extension) => name.endsWith(extension))) {
    return 'Upload a JPEG, PNG or WebP image.'
  }
  if (file.size === 0) {
    return 'This file is empty. Choose another image.'
  }
  if (file.size > MAX_IMAGE_BYTES) {
    return 'The image must be 5 MB or smaller.'
  }
  return undefined
}

export function imageDimensionsError({ width, height }: ImageDimensions): string | undefined {
  return Math.min(width, height) < MIN_IMAGE_DIMENSION
    ? `The image must be at least ${MIN_IMAGE_DIMENSION} × ${MIN_IMAGE_DIMENSION} px. This one is ${width} × ${height} px.`
    : undefined
}

export function formatDimensions(width: number | null, height: number | null): string | null {
  return width && height ? `${width} × ${height} px` : null
}
