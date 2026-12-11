import { useId, useRef, useState } from 'react'

import { ImageCropper } from '../../../components/common/ImageCropper'
import { Button } from '../../../components/ui/Button'
import {
  cropToSquare,
  maxCropZoom,
  readImageSource,
  type CropArea,
  type CroppedImage,
  type ImageSource,
} from '../../../utils/cropImage'
import {
  ACCEPTED_IMAGE_TYPES,
  EMPTY_IMAGE_SELECTION,
  formatDimensions,
  IMAGE_GUIDELINES,
  imageDimensionsError,
  imageFileError,
  MIN_IMAGE_DIMENSION,
  type ImageSelection,
} from '../../../utils/imageFile'

const PENDING_SELECTION: ImageSelection = { file: null, problem: 'Apply or cancel the crop first.' }

interface ImageFileFieldProps {
  label?: string
  error?: string
  disabled?: boolean
  onChange: (selection: ImageSelection) => void
}

export function ImageFileField({ label = 'Image file', error, disabled = false, onChange }: ImageFileFieldProps) {
  const fieldId = useId()
  const inputRef = useRef<HTMLInputElement>(null)
  const latestFile = useRef<File | null>(null)
  const [source, setSource] = useState<ImageSource | null>(null)
  const [cropped, setCropped] = useState<CroppedImage | null>(null)
  const [cropping, setCropping] = useState(false)
  const [applying, setApplying] = useState(false)
  const [problem, setProblem] = useState<string | undefined>()
  const shownError = error ?? problem

  const reject = (message: string) => {
    setProblem(message)
    onChange({ file: null, problem: message })
  }

  const handleFile = async (file: File | null) => {
    latestFile.current = file
    setSource(null)
    setCropped(null)
    setCropping(false)
    setProblem(undefined)
    if (!file) {
      onChange(EMPTY_IMAGE_SELECTION)
      return
    }
    const fileError = imageFileError(file)
    if (fileError) {
      reject(fileError)
      return
    }
    onChange(PENDING_SELECTION)
    const loaded = await readImageSource(file).catch(() => null)
    if (latestFile.current !== file) {
      return
    }
    const sourceError = loaded ? imageDimensionsError(loaded) : "This image couldn't be opened. Choose another one."
    if (sourceError) {
      reject(sourceError)
      return
    }
    setSource(loaded)
    setCropping(true)
  }

  const applyCrop = async (area: CropArea) => {
    if (!source) {
      return
    }
    setApplying(true)
    setProblem(undefined)
    try {
      const result = await cropToSquare(source, area)
      const resultError = imageFileError(result.file)
      if (resultError) {
        reject(resultError)
        return
      }
      setCropped(result)
      setCropping(false)
      onChange({ file: result.file })
    } catch {
      setProblem("The image couldn't be cropped. Try again or choose another one.")
    } finally {
      setApplying(false)
    }
  }

  const cancelCrop = () => {
    if (cropped) {
      setProblem(undefined)
      setCropping(false)
      onChange({ file: cropped.file })
      return
    }
    if (inputRef.current) {
      inputRef.current.value = ''
      inputRef.current.focus()
    }
    void handleFile(null)
  }

  const adjustCrop = () => {
    setCropping(true)
    onChange(PENDING_SELECTION)
  }

  return (
    <div className="form-field">
      <label className="form-label" htmlFor={fieldId}>
        {label}
      </label>
      <ul id={`${fieldId}-guidelines`} className="image-guidelines">
        {IMAGE_GUIDELINES.map((guideline) => (
          <li key={guideline}>{guideline}</li>
        ))}
      </ul>
      <input
        ref={inputRef}
        id={fieldId}
        className="input"
        type="file"
        accept={ACCEPTED_IMAGE_TYPES}
        disabled={disabled || applying}
        aria-invalid={shownError ? true : undefined}
        aria-describedby={`${fieldId}-guidelines ${fieldId}-message`}
        onChange={(event) => void handleFile(event.target.files?.[0] ?? null)}
      />
      {shownError ? (
        <p id={`${fieldId}-message`} className="field-error" role="alert">
          {shownError}
        </p>
      ) : (
        <p id={`${fieldId}-message`} className="helper-text">
          {`Photos must be at least ${MIN_IMAGE_DIMENSION} × ${MIN_IMAGE_DIMENSION} px. You can crop yours to a square after choosing it.`}
        </p>
      )}
      {source && cropping && (
        <ImageCropper
          image={source.url}
          maxZoom={maxCropZoom(source)}
          applying={applying}
          onApply={(area) => void applyCrop(area)}
          onCancel={cancelCrop}
        />
      )}
      {cropped && !cropping && (
        <figure className="image-preview">
          <img src={cropped.url} alt="Preview of the cropped image" />
          <figcaption>
            <span>{formatDimensions(cropped.side, cropped.side)}</span>
            <Button variant="secondary" onClick={adjustCrop} disabled={disabled} autoFocus>
              Adjust crop
            </Button>
          </figcaption>
        </figure>
      )}
    </div>
  )
}
