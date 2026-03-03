import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { cardAPI } from '../services/api'
import { useAuthStore } from '../store/authStore'
import toast from 'react-hot-toast'
import { Plus, CreditCard, Building2, User, Trash2 } from 'lucide-react'

function CardForm({ onSubmit, loading }) {
  const { employee } = useAuthStore()
  const [form, setForm] = useState({
    card_number_masked: '',
    card_alias: '',
    card_type: 'PERSONAL',
    owner_employee_id: employee?.employee_id || '',
    owner_name: employee?.name || '',
    api_connected: false,
  })

  const set = (key, val) => setForm(f => ({ ...f, [key]: val }))

  return (
    <form onSubmit={(e) => { e.preventDefault(); onSubmit(form) }} className="space-y-3">
      <div className="grid grid-cols-2 gap-3">
        <div className="col-span-2">
          <label className="block text-xs font-medium text-gray-600 mb-1">카드번호 (마스킹)</label>
          <input
            className="input-field"
            placeholder="1234-****-****-5678"
            value={form.card_number_masked}
            onChange={e => set('card_number_masked', e.target.value)}
            required
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-600 mb-1">카드 별칭</label>
          <input className="input-field" placeholder="예: 법인카드 1번" value={form.card_alias} onChange={e => set('card_alias', e.target.value)} />
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-600 mb-1">카드 유형</label>
          <select className="input-field" value={form.card_type} onChange={e => set('card_type', e.target.value)}>
            <option value="PERSONAL">개인카드</option>
            <option value="CORPORATE">법인카드</option>
          </select>
        </div>
      </div>
      <button type="submit" disabled={loading} className="btn-primary w-full">
        {loading ? '등록 중...' : '카드 등록'}
      </button>
    </form>
  )
}

export default function CardsPage() {
  const queryClient = useQueryClient()
  const [showForm, setShowForm] = useState(false)

  const { data } = useQuery({
    queryKey: ['cards'],
    queryFn: () => cardAPI.list(),
  })

  const createMutation = useMutation({
    mutationFn: (data) => cardAPI.create(data),
    onSuccess: () => {
      toast.success('카드가 등록되었습니다.')
      queryClient.invalidateQueries(['cards'])
      setShowForm(false)
    },
    onError: (err) => toast.error(err.response?.data?.detail || '카드 등록 실패'),
  })

  const deleteMutation = useMutation({
    mutationFn: (id) => cardAPI.delete(id),
    onSuccess: () => {
      toast.success('카드가 비활성화되었습니다.')
      queryClient.invalidateQueries(['cards'])
    },
  })

  const cards = data?.data || []

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-gray-900">카드 관리</h2>
        <button onClick={() => setShowForm(!showForm)} className="btn-primary flex items-center gap-2 text-sm">
          <Plus size={16} /> 카드 등록
        </button>
      </div>

      {showForm && (
        <div className="card border-2 border-blue-200">
          <h3 className="font-semibold text-gray-800 mb-4">새 카드 등록</h3>
          <CardForm onSubmit={createMutation.mutate} loading={createMutation.isPending} />
        </div>
      )}

      <div className="space-y-3">
        {cards.length === 0 ? (
          <div className="card text-center py-10 text-gray-400">
            <CreditCard size={40} className="mx-auto mb-2 opacity-30" />
            <p>등록된 카드가 없습니다</p>
          </div>
        ) : (
          cards.map((card) => (
            <div key={card.id} className="card flex items-center gap-4">
              <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${
                card.card_type === 'CORPORATE' ? 'bg-blue-100' : 'bg-purple-100'
              }`}>
                {card.card_type === 'CORPORATE'
                  ? <Building2 size={22} className="text-blue-600" />
                  : <User size={22} className="text-purple-600" />
                }
              </div>
              <div className="flex-1 min-w-0">
                <div className="font-semibold text-gray-900 truncate">
                  {card.card_alias || card.card_number_masked}
                </div>
                <div className="text-xs text-gray-400 mt-0.5">
                  {card.card_type === 'CORPORATE' ? '법인카드' : '개인카드'} · {card.owner_name} · {card.card_number_masked}
                </div>
              </div>
              <button
                onClick={() => deleteMutation.mutate(card.id)}
                className="text-gray-300 hover:text-red-400 transition-colors"
              >
                <Trash2 size={18} />
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
