import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { transactionAPI } from '../services/api'
import StatusBadge from '../components/StatusBadge'
import CameraCapture from '../components/CameraCapture'
import toast from 'react-hot-toast'
import { Camera, Send, Upload, Filter, CheckSquare, Square } from 'lucide-react'
import dayjs from 'dayjs'

const STATUSES = ['', 'READY', 'PENDING', 'SUBMITTED', 'APPROVED', 'REJECTED']

export default function TransactionsPage() {
  const queryClient = useQueryClient()
  const [statusFilter, setStatusFilter] = useState('')
  const [selected, setSelected] = useState([])
  const [showCamera, setShowCamera] = useState(false)
  const [uploadTargetId, setUploadTargetId] = useState(null)
  const [page, setPage] = useState(1)

  const { data, isLoading } = useQuery({
    queryKey: ['transactions', statusFilter, page],
    queryFn: () => transactionAPI.list({ status: statusFilter || undefined, page, size: 20 }),
  })

  const uploadMutation = useMutation({
    mutationFn: ({ id, file }) => transactionAPI.uploadReceipt(id, file),
    onSuccess: () => {
      toast.success('영수증이 업로드되었습니다.')
      queryClient.invalidateQueries(['transactions'])
      setShowCamera(false)
      setUploadTargetId(null)
    },
    onError: (err) => toast.error(err.response?.data?.detail || '업로드 실패'),
  })

  const submitSingleMutation = useMutation({
    mutationFn: (id) => transactionAPI.submitSingle(id),
    onSuccess: (res) => {
      if (res.data.success) {
        toast.success('결재 상신이 완료되었습니다.')
        queryClient.invalidateQueries(['transactions'])
      } else {
        toast.error(res.data.error || '상신 실패')
      }
    },
  })

  const submitBatchMutation = useMutation({
    mutationFn: () => transactionAPI.submitBatch({ transaction_ids: selected }),
    onSuccess: (res) => {
      const { success_count, fail_count } = res.data
      toast.success(`배치 상신: 성공 ${success_count}건, 실패 ${fail_count}건`)
      setSelected([])
      queryClient.invalidateQueries(['transactions'])
    },
  })

  const items = data?.data?.items || []
  const total = data?.data?.total || 0

  const toggleSelect = (id) => {
    setSelected((prev) => prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id])
  }

  const selectAll = () => {
    const eligibleIds = items
      .filter((t) => !['SUBMITTED', 'APPROVED'].includes(t.status))
      .map((t) => t.id)
    setSelected(eligibleIds)
  }

  const handleCameraCapture = (file) => {
    if (uploadTargetId) uploadMutation.mutate({ id: uploadTargetId, file })
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-gray-900">거래내역 ({total}건)</h2>
        {selected.length > 0 && (
          <button
            onClick={() => submitBatchMutation.mutate()}
            disabled={submitBatchMutation.isPending}
            className="btn-primary flex items-center gap-2 text-sm"
          >
            <Send size={15} />
            배치 상신 ({selected.length}건)
          </button>
        )}
      </div>

      {/* 필터 */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1">
        <Filter size={16} className="text-gray-400 flex-shrink-0" />
        {STATUSES.map((s) => (
          <button
            key={s}
            onClick={() => { setStatusFilter(s); setPage(1) }}
            className={`px-3 py-1.5 rounded-full text-xs font-medium whitespace-nowrap transition-colors ${
              statusFilter === s
                ? 'bg-blue-600 text-white'
                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            {s === '' ? '전체' : { READY:'미처리', PENDING:'처리중', SUBMITTED:'상신완료', APPROVED:'승인완료', REJECTED:'반려' }[s]}
          </button>
        ))}
      </div>

      {/* 전체 선택 */}
      {items.length > 0 && (
        <button onClick={selectAll} className="flex items-center gap-2 text-sm text-blue-600">
          {selected.length === items.filter(t => !['SUBMITTED','APPROVED'].includes(t.status)).length
            ? <CheckSquare size={16} />
            : <Square size={16} />
          }
          전체 선택
        </button>
      )}

      {/* 목록 */}
      {isLoading ? (
        <div className="text-center py-12 text-gray-400">로딩 중...</div>
      ) : items.length === 0 ? (
        <div className="card text-center py-12 text-gray-400">거래내역이 없습니다.</div>
      ) : (
        <div className="space-y-3">
          {items.map((tx) => (
            <div
              key={tx.id}
              className={`card cursor-pointer transition-all ${
                selected.includes(tx.id) ? 'border-blue-400 bg-blue-50' : ''
              }`}
              onClick={() => !['SUBMITTED', 'APPROVED'].includes(tx.status) && toggleSelect(tx.id)}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-gray-900 truncate">{tx.merchant_name}</span>
                    <StatusBadge status={tx.status} />
                  </div>
                  <div className="text-xs text-gray-400 mt-1">
                    {dayjs(tx.transaction_date).format('YYYY-MM-DD HH:mm')}
                    {tx.account_name && ` · ${tx.account_name}`}
                  </div>
                  {tx.receipt_path && (
                    <div className="text-xs text-green-600 mt-1">📎 영수증 첨부됨</div>
                  )}
                </div>
                <div className="ml-3 text-right">
                  <div className="font-bold text-gray-900">{Number(tx.amount).toLocaleString()}원</div>
                  {tx.vat > 0 && (
                    <div className="text-xs text-gray-400">부가세 {Number(tx.vat).toLocaleString()}원</div>
                  )}
                </div>
              </div>

              {/* 액션 버튼 */}
              <div className="flex gap-2 mt-3 pt-3 border-t border-gray-50" onClick={(e) => e.stopPropagation()}>
                {!tx.receipt_path && (
                  <>
                    <button
                      onClick={() => { setUploadTargetId(tx.id); setShowCamera(true) }}
                      className="flex items-center gap-1 text-xs px-3 py-1.5 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
                    >
                      <Camera size={13} /> 촬영
                    </button>
                    <label className="flex items-center gap-1 text-xs px-3 py-1.5 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors cursor-pointer">
                      <Upload size={13} /> 파일 선택
                      <input
                        type="file"
                        accept="image/*"
                        className="hidden"
                        onChange={(e) => {
                          if (e.target.files[0]) uploadMutation.mutate({ id: tx.id, file: e.target.files[0] })
                        }}
                      />
                    </label>
                  </>
                )}
                {['PENDING', 'READY'].includes(tx.status) && (
                  <button
                    onClick={() => submitSingleMutation.mutate(tx.id)}
                    disabled={submitSingleMutation.isPending}
                    className="flex items-center gap-1 text-xs px-3 py-1.5 bg-blue-600 text-white hover:bg-blue-700 rounded-lg transition-colors ml-auto"
                  >
                    <Send size={13} /> 상신
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* 페이징 */}
      {total > 20 && (
        <div className="flex justify-center gap-2 pt-2">
          <button onClick={() => setPage(p => Math.max(1, p-1))} disabled={page === 1} className="btn-secondary text-sm px-3 py-1.5">이전</button>
          <span className="px-3 py-1.5 text-sm text-gray-600">{page} / {Math.ceil(total/20)}</span>
          <button onClick={() => setPage(p => p+1)} disabled={page >= Math.ceil(total/20)} className="btn-secondary text-sm px-3 py-1.5">다음</button>
        </div>
      )}

      {/* 카메라 모달 */}
      {showCamera && (
        <CameraCapture
          onCapture={handleCameraCapture}
          onClose={() => { setShowCamera(false); setUploadTargetId(null) }}
        />
      )}
    </div>
  )
}
