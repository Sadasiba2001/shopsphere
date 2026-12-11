import { useId, useState } from 'react'
import Cropper from 'react-easy-crop'

import type { CropArea } from '../../utils/cropImage'
import { Button } from '../ui/Button'

const ZOOM_STEP = 0.01

interface ImageCropperProps {
  image: string
  maxZoom: number
  applying: boolean
  onApply: (area: CropArea) => void
  onCancel: () => void
}

export function ImageCropper({ image, maxZoom, applying, onApply, onCancel }: ImageCropperProps) {
  const zoomId = useId()
  const [position, setPosition] = useState({ x: 0, y: 0 })
  const [zoom, setZoom] = useState(1)
  const [area, setArea] = useState<CropArea | null>(null)
  const canZoom = maxZoom > 1

  return (
    <div className="image-cropper" role="group" aria-label="Crop image">
      <div className="image-cropper-stage">
        <Cropper
          image={image}
          aspect={1}
          crop={position}
          zoom={zoom}
          maxZoom={maxZoom}
          zoomWithScroll={false}
          onCropChange={setPosition}
          onZoomChange={setZoom}
          onCropAreaChange={(_, pixels) => setArea(pixels)}
          mediaProps={{ alt: 'Selected photo' }}
          cropperProps={{ 'aria-label': 'Crop area. Use the arrow keys to move the photo.' }}
        />
      </div>
      <label className="form-label" htmlFor={zoomId}>
        Zoom
      </label>
      <input
        id={zoomId}
        className="image-cropper-zoom"
        type="range"
        min={1}
        max={maxZoom}
        step={ZOOM_STEP}
        value={zoom}
        disabled={!canZoom || applying}
        onChange={(event) => setZoom(Number(event.target.value))}
      />
      <p className="helper-text">
        {canZoom
          ? 'Drag the photo to reposition it.'
          : 'Drag the photo to reposition it. It is too small to zoom in further.'}
      </p>
      <div className="image-cropper-actions">
        <Button variant="secondary" onClick={onCancel} disabled={applying}>
          Cancel crop
        </Button>
        <Button onClick={() => area && onApply(area)} loading={applying} disabled={!area}>
          Apply crop
        </Button>
      </div>
    </div>
  )
}
