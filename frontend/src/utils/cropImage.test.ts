import { beforeEach, describe, expect, it, vi } from 'vitest'

import { cropToSquare, maxCropZoom, type ImageSource } from './cropImage'

const drawImage = vi.fn()
const source: ImageSource = { url: 'data:image/png;base64,AA', name: 'my.photo.png', type: 'image/png', width: 3000, height: 2000 }

class LoadedImage {
  onload: (() => void) | null = null
  set src(_: string) {
    queueMicrotask(() => this.onload?.())
  }
}

beforeEach(() => {
  drawImage.mockClear()
  vi.stubGlobal('Image', LoadedImage)
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue({ drawImage } as unknown as null)
  vi.spyOn(HTMLCanvasElement.prototype, 'toBlob').mockImplementation((callback, type) =>
    callback(new Blob(['cropped'], { type })),
  )
})

describe('cropToSquare', () => {
  it('scales a large crop down to 1200 px without distortion', async () => {
    const cropped = await cropToSquare(source, { x: 500, y: 0, width: 2000, height: 2000 })

    expect(drawImage).toHaveBeenCalledWith(expect.anything(), 500, 0, 2000, 2000, 0, 0, 1200, 1200)
    expect(cropped.side).toBe(1200)
    expect(cropped.file.name).toBe('my.photo.webp')
    expect(cropped.file.type).toBe('image/webp')
  })

  it('never enlarges a small crop and keeps JPEG photos as JPEG', async () => {
    const photo = { ...source, name: 'photo.jpeg', type: 'image/jpeg' }
    const cropped = await cropToSquare(photo, { x: 10, y: 20, width: 700, height: 701 })

    expect(drawImage).toHaveBeenCalledWith(expect.anything(), 10, 20, 700, 700, 0, 0, 700, 700)
    expect(cropped.side).toBe(700)
    expect(cropped.file.name).toBe('photo.jpg')
  })
})

describe('maxCropZoom', () => {
  it('stops before the crop drops below the minimum size', () => {
    expect(maxCropZoom({ width: 1500, height: 1200 })).toBe(2)
    expect(maxCropZoom({ width: 6000, height: 6000 })).toBe(3)
    expect(maxCropZoom({ width: 600, height: 900 })).toBe(1)
  })
})
