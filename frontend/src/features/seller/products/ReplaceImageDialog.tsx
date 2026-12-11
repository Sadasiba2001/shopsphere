import { useState, type FormEvent } from 'react'

import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Modal } from '../../../components/ui/Modal'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import { replaceProductImage } from '../../../services/sellerProductService'
import { EMPTY_IMAGE_SELECTION, imageSelectionError, type ImageSelection } from '../../../utils/imageFile'
import { ImageFileField } from './ImageFileField'

const FORM_ID = 'replace-image-form'

interface ReplaceImageDialogProps {
  productId: number
  imageId: number
  onReplaced: (message: string) => Promise<void>
  onClose: () => void
}

export function ReplaceImageDialog({ productId, imageId, onReplaced, onClose }: ReplaceImageDialogProps) {
  const [selection, setSelection] = useState<ImageSelection>(EMPTY_IMAGE_SELECTION)
  const [fileError, setFileError] = useState<string | undefined>()
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const error = imageSelectionError(selection)
    setFileError(error)
    setFormError(null)
    if (error || !selection.file) {
      return
    }
    setSubmitting(true)
    try {
      const result = await replaceProductImage(productId, imageId, selection.file)
      onClose()
      await onReplaced(result.message)
    } catch (failure) {
      const imageError = fieldErrorsOf(failure).image?.[0]
      setFileError(imageError)
      setFormError(imageError ? null : errorMessage(failure))
      setSubmitting(false)
    }
  }

  return (
    <Modal
      title="Replace image"
      onClose={onClose}
      closeDisabled={submitting}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" form={FORM_ID} loading={submitting}>
            Replace image
          </Button>
        </>
      }
    >
      <form id={FORM_ID} className="stack stack-sm" onSubmit={handleSubmit} noValidate>
        <p>The new photo takes the place of the current one and keeps its alt text.</p>
        <ImageFileField
          error={fileError}
          disabled={submitting}
          onChange={(selected) => {
            setSelection(selected)
            setFileError(undefined)
          }}
        />
        {formError && <Alert tone="error">{formError}</Alert>}
      </form>
    </Modal>
  )
}
