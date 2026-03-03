import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { transactionAPI, adminAPI } from '../services/api'
import { useAuthStore } from '../store/authStore'
import StatusBadge from '../components/StatusBadge'
import { FileText, CreditCard, CheckCircle, Clock, AlertCircle, TrendingUp } from 'lucide-react'
import dayjs from 'dayjs'

function StatCard({ icon: Icon, label, value, color }) {
  return (
    <div className="card flex items-center gap-4">
      <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${color}`}>
        <Icon size={22} className="text-white" />
      </div>
      <div>
        <div className="text-2xl font-bold text-gray-900">{value}</div>
        <div className="text-sm text-gray-500">{label}</div>
      </div>
    </div>
  )
}

export default function DashboardPage() {
  const { employee } = useAuthStore()

  const { data: txData } = useQuery({
    queryKey: ['transactions', 'recent'],
    queryFn: () => transactionAPI.list({ page: 1, size: 5 }),
  })

  const { data: summaryData } = useQuery({
    queryKey: ['admin', 'summary'],
    queryFn: () => adminAPI.summary(),
    enabled: !!employee?.is_admin,
  })

  const txItems = txData?.data?.items || []
  const summary = summaryData?.data || {}

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-gray-900">안녕하세요, {employee?.name}님 👋</h2>
        <p className="text-gray-500 text-sm mt-1">{dayjs().format('YYYY년 MM월 DD일 (ddd)')} 경비 현황</p>
      </div>

      {/* 요약 카드 */}
      {employee?.is_admin && summary.status_counts && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <StatCard icon={AlertCircle} label="미처리" value={summary.status_counts.ready || 0} color="bg-gray-400" />
          <StatCard icon={Clock} label="처리중" value={summary.status_counts.pending || 0} color="bg-yellow-400" />
          <StatCard icon={FileText} label="상신완료" value={summary.status_counts.submitted || 0} color="bg-blue-500" />
          <StatCard icon={CheckCircle} label="승인완료" value={summary.status_counts.approved || 0} color="bg-green-500" />
        </div>
      )}

      {employee?.is_admin && summary.monthly_approved_amount !== undefined && (
        <div className="card flex items-center gap-4 bg-blue-600 text-white">
          <TrendingUp size={32} />
          <div>
            <div className="text-sm opacity-80">이번달 승인 경비 합계</div>
            <div className="text-2xl font-bold">{Number(summary.monthly_approved_amount).toLocaleString()}원</div>
          </div>
        </div>
      )}

      {/* 최근 거래내역 */}
      <div className="card">
        <h3 className="font-bold text-gray-800 mb-4">최근 거래내역</h3>
        {txItems.length === 0 ? (
          <div className="text-center py-10 text-gray-400">
            <FileText size={40} className="mx-auto mb-2 opacity-30" />
            <p>거래내역이 없습니다</p>
          </div>
        ) : (
          <div className="space-y-3">
            {txItems.map((tx) => (
              <div key={tx.id} className="flex items-center justify-between py-3 border-b border-gray-50 last:border-0">
                <div>
                  <div className="font-medium text-sm text-gray-900">{tx.merchant_name}</div>
                  <div className="text-xs text-gray-400 mt-0.5">
                    {dayjs(tx.transaction_date).format('MM/DD HH:mm')} · {tx.account_name || '계정 미분류'}
                  </div>
                </div>
                <div className="text-right">
                  <div className="font-bold text-sm text-gray-900">{Number(tx.amount).toLocaleString()}원</div>
                  <div className="mt-0.5"><StatusBadge status={tx.status} /></div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
