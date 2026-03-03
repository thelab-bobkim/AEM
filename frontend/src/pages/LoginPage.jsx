import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { authAPI } from '../services/api'
import { useAuthStore } from '../store/authStore'
import toast from 'react-hot-toast'
import { FileText, Lock, User } from 'lucide-react'

export default function LoginPage() {
  const [employeeId, setEmployeeId] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const { setAuth } = useAuthStore()
  const navigate = useNavigate()

  const handleLogin = async (e) => {
    e.preventDefault()
    if (!employeeId || !password) return toast.error('사원번호와 비밀번호를 입력하세요.')
    setLoading(true)
    try {
      const res = await authAPI.login(employeeId, password)
      setAuth(res.data.access_token, res.data.employee)
      toast.success(`${res.data.employee.name}님, 환영합니다!`)
      navigate('/')
    } catch (err) {
      toast.error(err.response?.data?.detail || '로그인에 실패했습니다.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-600 to-blue-800 flex items-center justify-center p-4">
      <div className="w-full max-w-sm">
        {/* 로고 */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-white rounded-2xl shadow-lg mb-4">
            <FileText size={32} className="text-blue-600" />
          </div>
          <h1 className="text-2xl font-bold text-white">경비관리 AEM</h1>
          <p className="text-blue-200 text-sm mt-1">다우오피스 경비 자동화 시스템</p>
        </div>

        {/* 로그인 폼 */}
        <div className="bg-white rounded-2xl shadow-xl p-6">
          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1.5">사원번호</label>
              <div className="relative">
                <User size={16} className="absolute left-3 top-3 text-gray-400" />
                <input
                  type="text"
                  value={employeeId}
                  onChange={(e) => setEmployeeId(e.target.value)}
                  placeholder="사원번호 입력"
                  className="input-field pl-9"
                  autoComplete="username"
                />
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1.5">비밀번호</label>
              <div className="relative">
                <Lock size={16} className="absolute left-3 top-3 text-gray-400" />
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="비밀번호 입력"
                  className="input-field pl-9"
                  autoComplete="current-password"
                />
              </div>
            </div>
            <button type="submit" disabled={loading} className="btn-primary w-full mt-2">
              {loading ? '로그인 중...' : '로그인'}
            </button>
          </form>
          <p className="text-center text-xs text-gray-400 mt-4">
            최초 로그인: 관리자에게 계정 발급 요청
          </p>
        </div>
      </div>
    </div>
  )
}
