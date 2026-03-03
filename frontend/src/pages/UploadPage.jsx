import React, { useState, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { cardAPI, transactionAPI, ocrAPI } from '../services/api'
import toast from 'react-hot-toast'
import CameraCapture from '../components/CameraCapture'
import { Camera, Upload, Scan, Plus, ChevronRight } from 'lucide-react'
import dayjs from 'dayjs'

export default function UploadPage() {
  const queryClient = useQueryClient()
  const fileRef = useRef(null)
  const [showCamera, setShowCamera] = useState(false)
  const [ocrResult, setOcrResult] = useState(null)
  const [ocrLoading, setOcrLoading] = useState(false)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [form, setForm] = useState({
    card_id: '',
    merchant_name: '',
    amount: '',
    vat: '',
    transaction_date: dayjs().format('YYYY-MM-DDTHH:mm'),
    account_name: '',
    description: '',
  })
  const [receiptFile, setReceiptFile] = useState(null)

  const { data: cardsData } = useQuery({
    queryKey: ['cards'],
    queryFn: () => cardAPI.list(),
  })
  const cards = cardsData?.data || []

  const set = (key, val) => setForm(f => ({ ...f, [key]: val }))

  const runOCR = async (file) => {
    setOcrLoading(true)
    try {
      const res = await ocrAPI.analyze(file)
      const r = res.data
      setOcrResult(r)
      if (r.merchant_name) set('merchant_name', r.merchant_name)
      if (r.amount) set('amount', String(r.amount))
      if (r.vat) set('vat', String(r.vat))
      if (r.transaction_date) set('transaction_date', r.transaction_date.slice(0, 16) || form.transaction_date)
      toast.success(`OCR 완료! 신뢰도: ${Math.round(r.confidence * 100)}%`)
    } catch {
      toast.error('OCR 분석 실패. 직접 입력해주세요.')
    } finally {
      setOcrLoading(false)
    }
  }

  const handleFile = async (file) => {
    if (!file) return
    setReceiptFile(file)
    setPreviewUrl(URL.createObjectURL(file))
    setShowCamera(false)
    await runOCR(file)
  }

  const createMutation = useMutation({
    mutationFn: async () => {
      if (!form.card_id) throw new Error('카드를 선택하세요.')
      if (!form.merchant_name) throw new Error('상호명을 입력하세요.')
      if (!form.amount) throw new Error('금액을 입력하세요.')

      const txRes = await transactionAPI.create({
        card_id: form.card_id,
        merchant_name: form.merchant_name,
        amount: Number(form.amount),
        vat: Number(form.vat || 0),
        transaction_date: new Date(form.transaction_date).toISOString(),
        account_name: form.account_name || null,
        description: form.description || null,
      })
      const txId = txRes.data.id
      if (receiptFile) {
        await transactionAPI.uploadReceipt(txId, receiptFile)
      }
      return txRes.data
    },
    onSuccess: () => {
      toast.success('경비가 등록되었습니다!')
      queryClient.invalidateQueries(['transactions'])
      setForm({ card_id: '', merchant_name: '', amount: '', vat: '', transaction_date: dayjs().format('YYYY-MM-DDTHH:mm'), account_name: '', description: '' })
      setReceiptFile(null)
      setPreviewUrl(null)
      setOcrResult(null)
    },
    onError: (err) => toast.error(err.message || err.response?.data?.detail || '등록 실패'),
  })

  return (
    <div className="space-y-5 max-w-lg mx-auto">
      <h2 className="text-xl font-bold text-gray-900">영수증 등록</h2>

      {/* 영수증 업로드 영역 */}
      <div className="card">
        <div className="text-sm font-medium text-gray-700 mb-3">1. 영수증 첨부 (OCR 자동 인식)</div>
        {previewUrl ? (
          <div className="relative">
            <img src={previewUrl} alt="영수증" className="w-full max-h-48 object-contain rounded-xl bg-gray-50" />
            <button
              onClick={() => { setPreviewUrl(null); setReceiptFile(null); setOcrResult(null) }}
              className="absolute top-2 right-2 bg-red-500 text-white rounded-full w-6 h-6 flex items-center justify-center text-xs"
            >✕</button>
            {ocrLoading && (
              <div className="absolute inset-0 bg-white/70 rounded-xl flex items-center justify-center">
                <div className="text-sm text-blue-600 font-medium animate-pulse">🔍 OCR 분석 중...</div>
              </div>
            )}
          </div>
        ) : (
          <div className="border-2 border-dashed border-gray-200 rounded-xl p-6 flex flex-col items-center gap-3">
            <div className="flex gap-3">
              <button onClick={() => setShowCamera(true)} className="flex items-center gap-2 btn-secondary text-sm">
                <Camera size={16} /> 카메라 촬영
              </button>
              <button onClick={() => fileRef.current?.click()} className="flex items-center gap-2 btn-secondary text-sm">
                <Upload size={16} /> 파일 선택
              </button>
            </div>
            <p className="text-xs text-gray-400">영수증을 촬영하거나 이미지를 선택하면 자동으로 내용을 인식합니다</p>
            <input ref={fileRef} type="file" accept="image/*" className="hidden" onChange={e => handleFile(e.target.files[0])} />
          </div>
        )}
        {ocrResult && (
          <div className="mt-2 p-2 bg-green-50 rounded-lg text-xs text-green-700 flex items-center gap-1">
            <Scan size={12} /> OCR 인식 완료 (신뢰도 {Math.round(ocrResult.confidence * 100)}%) - 내용을 확인 후 수정하세요
          </div>
        )}
      </div>

      {/* 정보 입력 */}
      <div className="card space-y-3">
        <div className="text-sm font-medium text-gray-700">2. 경비 정보 확인/입력</div>

        <div>
          <label className="block text-xs text-gray-500 mb-1">카드 선택 *</label>
          <select className="input-field" value={form.card_id} onChange={e => set('card_id', e.target.value)} required>
            <option value="">카드를 선택하세요</option>
            {cards.map(c => (
              <option key={c.id} value={c.id}>
                {c.card_alias || c.card_number_masked} ({c.card_type === 'CORPORATE' ? '법인' : '개인'})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs text-gray-500 mb-1">상호명 *</label>
          <input className="input-field" placeholder="상호명" value={form.merchant_name} onChange={e => set('merchant_name', e.target.value)} required />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-xs text-gray-500 mb-1">결제금액 (원) *</label>
            <input type="number" className="input-field" placeholder="0" value={form.amount} onChange={e => set('amount', e.target.value)} required />
          </div>
          <div>
            <label className="block text-xs text-gray-500 mb-1">부가세 (원)</label>
            <input type="number" className="input-field" placeholder="0" value={form.vat} onChange={e => set('vat', e.target.value)} />
          </div>
        </div>

        <div>
          <label className="block text-xs text-gray-500 mb-1">결제일시 *</label>
          <input type="datetime-local" className="input-field" value={form.transaction_date} onChange={e => set('transaction_date', e.target.value)} required />
        </div>

        <div>
          <label className="block text-xs text-gray-500 mb-1">계정과목</label>
          <select className="input-field" value={form.account_name} onChange={e => set('account_name', e.target.value)}>
            <option value="">선택 (선택사항)</option>
            <option value="소모품비">소모품비</option>
            <option value="복리후생비">복리후생비</option>
            <option value="접대비">접대비</option>
            <option value="교통비">교통비</option>
            <option value="회의비">회의비</option>
            <option value="통신비">통신비</option>
            <option value="교육훈련비">교육훈련비</option>
            <option value="광고선전비">광고선전비</option>
            <option value="수수료">수수료</option>
            <option value="기타비용">기타비용</option>
          </select>
        </div>

        <div>
          <label className="block text-xs text-gray-500 mb-1">비고</label>
          <textarea className="input-field" rows={2} placeholder="내역 설명 (선택사항)" value={form.description} onChange={e => set('description', e.target.value)} />
        </div>

        <button
          onClick={() => createMutation.mutate()}
          disabled={createMutation.isPending}
          className="btn-primary w-full flex items-center justify-center gap-2"
        >
          <Plus size={16} />
          {createMutation.isPending ? '등록 중...' : '경비 등록'}
          <ChevronRight size={16} />
        </button>
      </div>

      {showCamera && (
        <CameraCapture onCapture={handleFile} onClose={() => setShowCamera(false)} />
      )}
    </div>
  )
}
