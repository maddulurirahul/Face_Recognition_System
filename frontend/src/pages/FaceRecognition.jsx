import { useEffect, useRef, useState } from 'react'
import {
  AlertCircle,
  Camera,
  CheckCircle2,
  Info,
  LoaderCircle,
  ScanFace,
  ShieldAlert,
  X
} from 'lucide-react'

import { apiFetch } from '../api'
import './FaceRecognition.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8001'
const MAX_IMAGE_SIZE = 5 * 1024 * 1024

function isValidDetectionResult(data) {
  return Boolean(
    data &&
    typeof data === 'object' &&
    Number.isInteger(data.face_count) &&
    data.face_count >= 0 &&
    Array.isArray(data.faces) &&
    data.faces.length === data.face_count &&
    data.faces.every((face) =>
      face &&
      ['x', 'y', 'width', 'height'].every(
        (key) => Number.isFinite(face[key])
      )
    )
  )
}

function FaceRecognition() {
  const [backendStatus, setBackendStatus] = useState('Checking')
  const [capturedPreviewUrl, setCapturedPreviewUrl] = useState('')
  const [detectionResult, setDetectionResult] = useState(null)
  const [detectionError, setDetectionError] = useState('')
  const [cameraError, setCameraError] = useState('')
  const [isDetecting, setIsDetecting] = useState(false)
  const [isCameraOpen, setIsCameraOpen] = useState(false)
  const [previewSize, setPreviewSize] = useState({ width: 0, height: 0 })
  const [imageSize, setImageSize] = useState({ width: 0, height: 0 })
  const [videoReady, setVideoReady] = useState(false)

  const previewRef = useRef(null)
  const videoRef = useRef(null)
  const streamRef = useRef(null)
  const requestControllerRef = useRef(null)

  const cameraSupported = Boolean(
    typeof navigator !== 'undefined' &&
    navigator.mediaDevices?.getUserMedia
  )

  useEffect(() => {
    let cancelled = false

    fetch(`${API_URL}/api/health`)
      .then((response) => {
        if (!response.ok) {
          throw new Error('Backend is unavailable.')
        }
        return response.json()
      })
      .then(() => {
        if (!cancelled) setBackendStatus('Connected')
      })
      .catch(() => {
        if (!cancelled) setBackendStatus('Unavailable')
      })

    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    const element = previewRef.current
    if (!element) return undefined

    const observer = new ResizeObserver((entries) => {
      const { width, height } = entries[0].contentRect
      setPreviewSize({ width, height })
    })

    observer.observe(element)
    return () => observer.disconnect()
  }, [])

  useEffect(() => {
    if (!capturedPreviewUrl) return undefined
    return () => URL.revokeObjectURL(capturedPreviewUrl)
  }, [capturedPreviewUrl])

  useEffect(() => () => {
    requestControllerRef.current?.abort()
    streamRef.current?.getTracks().forEach((track) => track.stop())
    streamRef.current = null
  }, [])

  useEffect(() => {
    if (!isCameraOpen || !videoRef.current || !streamRef.current) return

    videoRef.current.srcObject = streamRef.current
    videoRef.current.play().catch(() => {
      setCameraError('Camera preview could not be started. Try reopening the camera.')
    })
  }, [isCameraOpen])

  const handleOpenCamera = async () => {
    setCameraError('')
    setDetectionError('')
    setDetectionResult(null)
    setCapturedPreviewUrl('')
    setImageSize({ width: 0, height: 0 })
    setVideoReady(false)

    if (!cameraSupported) {
      setCameraError(
        'Camera access is unavailable in this browser or page context. Use a supported browser on localhost or HTTPS.'
      )
      return
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: 'user' } },
        audio: false
      })

      streamRef.current = stream
      setIsCameraOpen(true)
    } catch (error) {
      const messages = {
        NotAllowedError: 'Camera permission was denied. Allow camera access in browser settings and retry.',
        SecurityError: 'Camera access requires localhost or a secure HTTPS page.',
        NotFoundError: 'No camera was found. Connect a camera and retry.',
        NotReadableError: 'The camera is in use by another application or is unavailable.'
      }
      setCameraError(
        messages[error?.name] ||
        'Unable to access the camera. Check browser permissions and camera availability.'
      )
    }
  }

  const handleCloseCamera = () => {
    streamRef.current?.getTracks().forEach((track) => track.stop())
    streamRef.current = null

    if (videoRef.current) {
      videoRef.current.srcObject = null
    }

    setVideoReady(false)
    setIsCameraOpen(false)
  }

  const handleCaptureAndDetect = async () => {
    const video = videoRef.current
    if (!video?.videoWidth || !video.videoHeight || isDetecting) {
      setCameraError('Camera is not ready yet. Wait for the preview and try again.')
      return
    }

    setCameraError('')
    setDetectionError('')
    setDetectionResult(null)
    setIsDetecting(true)

    try {
      const canvas = document.createElement('canvas')
      canvas.width = video.videoWidth
      canvas.height = video.videoHeight

      const context = canvas.getContext('2d')
      if (!context) {
        throw new Error('Unable to capture a camera frame.')
      }

      context.drawImage(video, 0, 0, canvas.width, canvas.height)
      const blob = await new Promise((resolve) => {
        canvas.toBlob(resolve, 'image/jpeg', 0.85)
      })

      if (!blob) {
        throw new Error('Photo capture failed. Please try again.')
      }
      if (blob.size > MAX_IMAGE_SIZE) {
        throw new Error('Captured image exceeds the 5 MB limit.')
      }

      setCapturedPreviewUrl(URL.createObjectURL(blob))
      setImageSize({ width: canvas.width, height: canvas.height })
      handleCloseCamera()

      const formData = new FormData()
      formData.append('file', blob, 'camera-capture.jpg')
      const controller = new AbortController()
      requestControllerRef.current = controller

      const response = await apiFetch('/api/face-detection/detect', {
        method: 'POST',
        body: formData,
        signal: controller.signal
      })
      const data = await response.json().catch(() => null)

      if (!response.ok) {
        throw new Error(
          typeof data?.detail === 'string'
            ? data.detail
            : 'Face detection failed.'
        )
      }
      if (!isValidDetectionResult(data)) {
        throw new Error('The detection service returned an invalid result.')
      }

      setDetectionResult(data)
    } catch (error) {
      if (error?.name !== 'AbortError') {
        setDetectionError(error.message || 'Face detection failed.')
      }
    } finally {
      requestControllerRef.current = null
      setIsDetecting(false)
    }
  }

  const faces = Array.isArray(detectionResult?.faces)
    ? detectionResult.faces
    : []
  const detectedCount = detectionResult?.face_count
  const hasDetectedFace = Number.isFinite(detectedCount) && detectedCount > 0
  const detectionLabel = !hasDetectedFace
    ? 'No face detected'
    : detectedCount === 1
      ? 'Face detected'
      : 'Multiple faces detected'

  return (
    <div className="fl-recognition-page">
      <section className="fl-recognition-heading">
        <div>
          <span className="fl-eyebrow">STUDENT ATTENDANCE WORKSPACE</span>
          <h1>Camera face detection</h1>
          <p>
            Capture a camera frame for face detection. Student identity
            verification and automatic attendance are currently unavailable.
          </p>
        </div>
        <div className="fl-recognition-heading-icon" aria-hidden="true">
          <ScanFace size={30} />
        </div>
      </section>

      <section className="fl-recognition-status-strip" aria-label="System status">
        <div className="fl-recognition-status-item">
          <span className={`fl-recognition-status-dot ${backendStatus === 'Connected' ? 'is-ready' : ''}`} />
          <span>Detection service</span>
          <strong>{backendStatus}</strong>
        </div>
        <div className="fl-recognition-status-item">
          <span className={`fl-recognition-status-dot ${cameraSupported ? 'is-ready' : 'is-offline'}`} />
          <span>Camera access</span>
          <strong>{cameraSupported ? 'Supported' : 'Unavailable'}</strong>
        </div>
      </section>

      <div className="fl-recognition-workspace">
        <section className="fl-panel fl-recognition-capture">
          <div className="fl-recognition-panel-heading">
            <div className="fl-recognition-panel-icon">
              <Camera size={19} />
            </div>
            <div>
              <h2>Camera input</h2>
              <p>Only a captured camera frame is sent for face detection.</p>
            </div>
          </div>

          <div
            className={`fl-recognition-preview ${isCameraOpen ? 'fl-recognition-video-preview' : ''}`}
            ref={previewRef}
          >
            {isCameraOpen ? (
              <>
                <video
                  ref={videoRef}
                  autoPlay
                  playsInline
                  muted
                  onLoadedMetadata={() => setVideoReady(true)}
                  aria-label="Live camera preview"
                />
                <span className="fl-recognition-live-indicator">
                  <span /> Live camera
                </span>
              </>
            ) : capturedPreviewUrl ? (
              <>
                <img
                  src={capturedPreviewUrl}
                  alt="Captured camera frame"
                  onLoad={(event) => {
                    setImageSize({
                      width: event.currentTarget.naturalWidth,
                      height: event.currentTarget.naturalHeight
                    })
                  }}
                />
                {detectionResult?.faces?.map((face, index) => {
                  if (
                    !imageSize.width ||
                    !imageSize.height ||
                    !previewSize.width ||
                    !previewSize.height
                  ) {
                    return null
                  }

                  const scale = Math.min(
                    previewSize.width / imageSize.width,
                    previewSize.height / imageSize.height
                  )
                  const displayedWidth = imageSize.width * scale
                  const displayedHeight = imageSize.height * scale
                  const offsetX = (previewSize.width - displayedWidth) / 2
                  const offsetY = (previewSize.height - displayedHeight) / 2

                  return (
                    <div
                      key={`${face.x}-${face.y}-${index}`}
                      className="fl-recognition-face-box"
                      style={{
                        left: `${offsetX + face.x * scale}px`,
                        top: `${offsetY + face.y * scale}px`,
                        width: `${face.width * scale}px`,
                        height: `${face.height * scale}px`
                      }}
                    >
                      <span>Face {index + 1}</span>
                    </div>
                  )
                })}
              </>
            ) : (
              <div className="fl-recognition-empty-state">
                <span><Camera size={25} /></span>
                <strong>Camera preview is off</strong>
                <p>Open the camera, position one face in view, then capture a frame.</p>
              </div>
            )}
          </div>

          <div className="fl-recognition-camera-controls">
            {isCameraOpen ? (
              <>
                <button
                  type="button"
                  className="fl-recognition-button fl-recognition-button-primary"
                  onClick={handleCaptureAndDetect}
                  disabled={!videoReady || isDetecting}
                >
                  {isDetecting
                    ? <LoaderCircle size={17} className="fl-recognition-spin" />
                    : <ScanFace size={17} />}
                  {isDetecting ? 'Detecting faces...' : 'Capture & detect'}
                </button>
                <button
                  type="button"
                  className="fl-recognition-button fl-recognition-button-secondary"
                  onClick={handleCloseCamera}
                  disabled={isDetecting}
                >
                  <X size={17} /> Stop camera
                </button>
              </>
            ) : (
              <button
                type="button"
                className="fl-recognition-button fl-recognition-button-primary"
                onClick={handleOpenCamera}
                disabled={!cameraSupported || isDetecting}
              >
                <Camera size={17} />
                {capturedPreviewUrl ? 'Capture another frame' : 'Open camera'}
              </button>
            )}
          </div>

          <div className="fl-recognition-quality-note">
            <Info size={17} />
            <p>
              Use a clear, well-lit view with one face visible. Captures are
              sent only to the face-detection endpoint; they do not verify a
              student or record attendance.
            </p>
          </div>

          {cameraError && (
            <p className="fl-recognition-error" role="alert">
              <AlertCircle size={16} /> {cameraError}
            </p>
          )}
          {detectionError && (
            <p className="fl-recognition-error" role="alert">
              <AlertCircle size={16} /> {detectionError}
            </p>
          )}
        </section>

        <section className="fl-panel fl-recognition-results">
          <div className="fl-recognition-panel-heading">
            <div className="fl-recognition-panel-icon is-cyan">
              <ScanFace size={19} />
            </div>
            <div>
              <h2>Detection results</h2>
              <p>Face locations returned for the captured frame.</p>
            </div>
          </div>

          {detectionResult ? (
            <div className="fl-recognition-result-content">
              <div className={`fl-recognition-result-summary ${hasDetectedFace ? 'has-face' : 'no-face'}`}>
                <div className="fl-recognition-result-symbol">
                  {hasDetectedFace ? <CheckCircle2 size={22} /> : <ScanFace size={22} />}
                </div>
                <div>
                  <span>Detection status</span>
                  <strong>{detectionLabel}</strong>
                  {detectionResult.message && (
                    <small className="fl-recognition-api-message">
                      {detectionResult.message}
                    </small>
                  )}
                </div>
                <div className="fl-recognition-count">
                  <strong>{detectedCount}</strong>
                  <span>{detectedCount === 1 ? 'face' : 'faces'}</span>
                </div>
              </div>

              {faces.length > 0 && (
                <div className="fl-recognition-face-list">
                  <div className="fl-recognition-list-heading">
                    <h3>Detected face locations</h3>
                    <span>{faces.length} {faces.length === 1 ? 'result' : 'results'}</span>
                  </div>
                  {faces.map((face, index) => (
                    <article
                      className="fl-recognition-face-item"
                      key={`${face.x}-${face.y}-${index}`}
                    >
                      <div className="fl-recognition-face-item-title">
                        <span className="fl-recognition-face-number">
                          {String(index + 1).padStart(2, '0')}
                        </span>
                        <strong>Face {index + 1}</strong>
                      </div>
                      <dl>
                        <div><dt>X</dt><dd>{face.x}</dd></div>
                        <div><dt>Y</dt><dd>{face.y}</dd></div>
                        <div><dt>Width</dt><dd>{face.width}px</dd></div>
                        <div><dt>Height</dt><dd>{face.height}px</dd></div>
                      </dl>
                    </article>
                  ))}
                </div>
              )}
            </div>
          ) : detectionError ? (
            <div className="fl-recognition-empty-state is-error">
              <span><AlertCircle size={23} /></span>
              <strong>Detection could not be completed</strong>
              <p>{detectionError}</p>
            </div>
          ) : (
            <div className="fl-recognition-empty-state">
              <span><ScanFace size={27} /></span>
              <strong>{isDetecting ? 'Analyzing captured frame' : 'Ready when you are'}</strong>
              <p>
                {isDetecting
                  ? 'The detection service is processing the camera capture.'
                  : 'Open the camera and capture a frame to view the actual detection result.'}
              </p>
            </div>
          )}

          <div className="fl-recognition-match-notice">
            <ShieldAlert size={18} />
            <div>
              <strong>Student identity and attendance unavailable</strong>
              <p>
                Face detection does not identify a student. Enrollment and
                registered-student matching remain disabled pending independent
                authorization verification; no attendance is recorded here.
              </p>
            </div>
          </div>

          <div className="fl-recognition-identity-status">
            <div className="fl-recognition-identity-icon">
              <ShieldAlert size={17} />
            </div>
            <div>
              <span>Registered student matching</span>
              <strong>Unavailable by design</strong>
            </div>
            <span className="fl-recognition-unavailable-badge">Not enabled</span>
          </div>
        </section>
      </div>
    </div>
  )
}

export default FaceRecognition
