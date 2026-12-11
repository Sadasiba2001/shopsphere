import { useState, type FormEvent } from 'react'

import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input } from '../../../components/ui/Input'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import { uploadProductImage } from '../../../services/sellerProductService'
import { EMPTY_IMAGE_SELECTION, imageSelectionError, type ImageSelection } from '../../../utils/imageFile'
import { ImageFileField } from './ImageFileField'

const ALT_TEXT_MAX_LENGTH = 200

interface AddImageFormProps {
  productId: number
  onUploaded: (message: string) => Promise<void>
}

export function AddImageForm({ productId, onUploaded }: AddImageFormProps) {
  const [uploadCount, setUploadCount] = useState(0)
  const [selection, setSelection] = useState<ImageSelection>(EMPTY_IMAGE_SELECTION)
  const [altText, setAltText] = useState('')
  const [makePrimary, setMakePrimary] = useState(false)
  const [fileError, setFileError] = useState<string | undefined>()
  const [formError, setFormError] = useState<string | null>(null)
  const [uploading, setUploading] = useState(false)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const error = imageSelectionError(selection)
    setFileError(error)
    setFormError(null)
    if (error || !selection.file) {
      return
    }
    setUploading(true)
    try {
      const result = await uploadProductImage(productId, {
        image: selection.file,
        altText: altText.trim(),
        isPrimary: makePrimary,
      })
      setSelection(EMPTY_IMAGE_SELECTION)
      setAltText('')
      setMakePrimary(false)
      setUploadCount((count) => count + 1)
      await onUploaded(result.message)
    } catch (failure) {
      const imageError = fieldErrorsOf(failure).image?.[0]
      setFileError(imageError)
      setFormError(imageError ? null : errorMessage(failure))
    } finally {
      setUploading(false)
    }
  }

  return (
    <form className="image-upload" aria-label="Add an image" onSubmit={handleSubmit} noValidate>
      <h3 className="form-section-title">Add an image</h3>
      <ImageFileField
        key={uploadCount}
        error={fileError}
        disabled={uploading}
        onChange={(selected) => {
          setSelection(selected)
          setFileError(undefined)
        }}
      />
      <Input
        label="Alt text"
        value={altText}
        maxLength={ALT_TEXT_MAX_LENGTH}
        onChange={(event) => setAltText(event.target.value)}
        helperText="Optional. Describe the photo for people using screen readers."
      />
      <label className="checkbox-field">
        <input type="checkbox" checked={makePrimary} onChange={(event) => setMakePrimary(event.target.checked)} />
        <span>Make this the main image</span>
      </label>
      {formError && (
        <div className="form-field">
          <Alert tone="error">{formError}</Alert>
        </div>
      )}
      <div className="form-actions">
        <Button type="submit" loading={uploading}>
          Upload image
        </Button>
      </div>
    </form>
  )
}
