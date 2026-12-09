// Photos are shrunk in the browser before upload: fewer bytes to send and fewer image
// tokens to pay for, with text still readable (ARCHITECTURE.md section 13).
export const MAX_EDGE_PX = 1500
const JPEG_QUALITY = 0.85

/** The size to draw at: the long edge at most `maxEdge`, never enlarged. */
export function scaledSize(
  width: number,
  height: number,
  maxEdge = MAX_EDGE_PX,
): { width: number; height: number } {
  const scale = Math.min(1, maxEdge / Math.max(width, height))
  return { width: Math.round(width * scale), height: Math.round(height * scale) }
}

/**
 * Decode any photo the browser can read (including HEIC on iPhones) and re-encode it as
 * a JPEG with the long edge at most 1500 px. Re-encoding also drops EXIF data such as
 * the location where the photo was taken.
 */
export async function resizeForUpload(file: Blob): Promise<Blob> {
  let bitmap: ImageBitmap
  try {
    bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' })
  } catch {
    throw new Error('This photo could not be opened. Try a JPEG or PNG, or a screenshot.')
  }
  const { width, height } = scaledSize(bitmap.width, bitmap.height)
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const context = canvas.getContext('2d')
  if (!context) throw new Error('This browser cannot prepare the photo.')
  context.drawImage(bitmap, 0, 0, width, height)
  bitmap.close()

  return new Promise((resolve, reject) => {
    canvas.toBlob(
      (blob) => {
        if (blob) resolve(blob)
        else reject(new Error('This browser cannot prepare the photo.'))
      },
      'image/jpeg',
      JPEG_QUALITY,
    )
  })
}
