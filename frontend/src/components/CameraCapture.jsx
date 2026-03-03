import React, { useState, useRef, useCallback } from 'react'
import { Camera, X, RotateCcw, Check } from 'lucide-react'

export default function CameraCapture({ onCapture, onClose }) {
  const [stream, setStream] = useState(null)
  const [capturedImage, setCapturedImage] = useState(null)
  const videoRef = useRef(null)
  const canvasRef = useRef(null)

  const startCamera = useCallback(async () => {
    try {
      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment', width: { ideal: 1920 }, height: { ideal: 1080 } },
      })
      setStream(mediaStream)
      if (videoRef.current) videoRef.current.srcObject = mediaStream
    } catch (err) {
      alert('카메라 접근 권한이 필요합니다.')
    }
  }, [])

  const stopCamera = useCallback(() => {
    if (stream) stream.getTracks().forEach((t) => t.stop())
    setStream(null)
  }, [stream])

  const capture = () => {
    const video = videoRef.current
    const canvas = canvasRef.current
    if (!video || !canvas) return
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    canvas.getContext('2d').drawImage(video, 0, 0)
    canvas.toBlob((blob) => {
      const url = URL.createObjectURL(blob)
      setCapturedImage({ url, blob })
      stopCamera()
    }, 'image/jpeg', 0.9)
  }

  const confirm = () => {
    if (capturedImage) {
      const file = new File([capturedImage.blob], 'receipt.jpg', { type: 'image/jpeg' })
      onCapture(file)
    }
  }

  const retake = () => {
    setCapturedImage(null)
    startCamera()
  }

  React.useEffect(() => {
    startCamera()
    return () => stopCamera()
  }, [])

  return (
    <div className="fixed inset-0 bg-black z-50 flex flex-col">
      {/* 헤더 */}
      <div className="flex justify-between items-center p-4 text-white">
        <span className="font-semibold">영수증 촬영</span>
        <button onClick={() => { stopCamera(); onClose(); }}>
          <X size={24} />
        </button>
      </div>

      {/* 뷰파인더 */}
      <div className="flex-1 relative flex items-center justify-center">
        {capturedImage ? (
          <img src={capturedImage.url} className="max-h-full max-w-full object-contain" alt="캡처된 영수증" />
        ) : (
          <video ref={videoRef} autoPlay playsInline className="max-h-full max-w-full object-contain" />
        )}
        {/* 가이드 라인 */}
        {!capturedImage && (
          <div className="absolute inset-8 border-2 border-white border-dashed rounded-lg opacity-50 pointer-events-none" />
        )}
      </div>

      <canvas ref={canvasRef} className="hidden" />

      {/* 버튼 */}
      <div className="flex justify-center items-center gap-8 p-8">
        {capturedImage ? (
          <>
            <button onClick={retake} className="flex flex-col items-center text-white gap-1">
              <div className="w-14 h-14 rounded-full bg-gray-600 flex items-center justify-center">
                <RotateCcw size={24} />
              </div>
              <span className="text-xs">다시 찍기</span>
            </button>
            <button onClick={confirm} className="flex flex-col items-center text-white gap-1">
              <div className="w-16 h-16 rounded-full bg-green-500 flex items-center justify-center">
                <Check size={28} />
              </div>
              <span className="text-xs">사용하기</span>
            </button>
          </>
        ) : (
          <button
            onClick={capture}
            className="w-20 h-20 rounded-full bg-white border-4 border-gray-300 flex items-center justify-center"
          >
            <Camera size={32} className="text-gray-800" />
          </button>
        )}
      </div>
    </div>
  )
}
