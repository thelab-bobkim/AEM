import React from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import { adminAPI } from '../services/api'
import toast from 'react-hot-toast'
import { Bell, TrendingUp, Users, AlertCircle } from 'lucide-react'

export default function AdminPage() {
  const { data: summaryData } = useQuery({ queryKey: ['admin','summary'], queryFn: () => adminAPI.summary() })
  const { data: pendingData, refetch } = useQuery({ queryKey: ['admin','pending'], queryFn: () => adminAPI.pendingEmployees() })

  const reminderMutation = useMutation({
    mutationFn: (ids) => adminAPI.sendReminder(ids),
    onSuccess: (res) => toast.success(res.data.message),
    onError: () => toast.error('알림 발송 실패'),
  })

  const summary = summaryData?.data || {}
  const pendingEmployees = pendingData?.data || []

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold text-gray-900">관리자 대시보드</h2>

      {/* 요약 */}
      {summary.status_counts && (
        <div className="grid grid-cols-2 gap-4">
          {[
            { label: '미처리', val: summary.status_counts.ready, color: 'text-gray-600' },
            { label: '처리중', val: summary.status_counts.pending, color: 'text-yellow-600' },
            { label: '상신완료', val: summary.status_counts.submitted, color: 'text-blue-600' },
            { label: '승인완료', val: summary.status_counts.approved, color: 'text-green-600' },
          ].map(({ label, val, color }) => (
            <div key={label} className="card text-center">
              <div className={`text-2xl font-bold ${color}`}>{val}</div>
              <div className="text-sm text-gray-500 mt-1">{label}</div>
            </div>
          ))}
        </div>
      )}

      {summary.monthly_approved_amount !== undefined && (
        <div className="card bg-gradient-to-r from-blue-500 to-blue-600 text-white flex items-center gap-4">
          <TrendingUp size={32} />
          <div>
            <div className="text-sm opacity-80">이번달 ({summary.month}) 승인 경비</div>
            <div className="text-2xl font-bold">{Number(summary.monthly_approved_amount).toLocaleString()}원</div>
          </div>
        </div>
      )}

      {/* 미처리 직원 목록 */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-bold text-gray-800 flex items-center gap-2">
            <Users size={18} /> 미처리 내역 직원 ({pendingEmployees.length}명)
          </h3>
          <button
            onClick={() => reminderMutation.mutate(null)}
            disabled={reminderMutation.isPending || pendingEmployees.length === 0}
            className="flex items-center gap-1.5 text-sm bg-orange-500 hover:bg-orange-600 text-white px-3 py-1.5 rounded-lg transition-colors disabled:opacity-50"
          >
            <Bell size={14} /> 전체 독려 발송
          </button>
        </div>

        {pendingEmployees.length === 0 ? (
          <div className="text-center py-8 text-gray-400">미처리 내역이 없습니다 🎉</div>
        ) : (
          <div className="space-y-3">
            {pendingEmployees.map((emp) => (
              <div key={emp.employee_id} className="flex items-center justify-between py-3 border-b border-gray-50 last:border-0">
                <div>
                  <div className="font-medium text-sm text-gray-900">{emp.name}</div>
                  <div className="text-xs text-gray-400">{emp.employee_id} · {emp.pending_count}건 미처리</div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="text-right">
                    <div className="text-sm font-bold text-orange-600">{Number(emp.pending_amount).toLocaleString()}원</div>
                  </div>
                  <button
                    onClick={() => reminderMutation.mutate([emp.employee_id])}
                    className="text-xs px-2.5 py-1.5 bg-orange-50 text-orange-600 hover:bg-orange-100 rounded-lg transition-colors"
                  >
                    <Bell size={13} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
