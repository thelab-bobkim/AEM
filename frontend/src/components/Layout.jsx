import React from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard, CreditCard, FileText, Camera, LogOut, Settings, Users
} from 'lucide-react'
import { useAuthStore } from '../store/authStore'
import clsx from 'clsx'

const navItems = [
  { to: '/', icon: LayoutDashboard, label: '대시보드' },
  { to: '/cards', icon: CreditCard, label: '카드 관리' },
  { to: '/transactions', icon: FileText, label: '거래내역' },
  { to: '/upload', icon: Camera, label: '영수증 등록' },
]

const adminItems = [
  { to: '/admin', icon: Users, label: '관리자' },
]

export default function Layout({ children }) {
  const location = useLocation()
  const navigate = useNavigate()
  const { employee, logout } = useAuthStore()

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col md:flex-row">
      {/* 사이드바 (데스크탑) */}
      <aside className="hidden md:flex flex-col w-64 bg-white border-r border-gray-100 shadow-sm min-h-screen">
        {/* 로고 */}
        <div className="p-6 border-b border-gray-100">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-blue-600 rounded-xl flex items-center justify-center">
              <FileText size={18} className="text-white" />
            </div>
            <div>
              <div className="font-bold text-gray-900 text-sm">경비관리 AEM</div>
              <div className="text-xs text-gray-400">다우오피스 연동</div>
            </div>
          </div>
        </div>

        {/* 직원 정보 */}
        <div className="px-4 py-3 mx-3 mt-3 bg-blue-50 rounded-xl">
          <div className="text-sm font-semibold text-blue-900">{employee?.name}</div>
          <div className="text-xs text-blue-600">{employee?.department} · {employee?.employee_id}</div>
        </div>

        {/* 네비게이션 */}
        <nav className="flex-1 px-3 py-4 space-y-1">
          {navItems.map(({ to, icon: Icon, label }) => (
            <Link
              key={to}
              to={to}
              className={clsx(
                'flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors',
                location.pathname === to
                  ? 'bg-blue-600 text-white'
                  : 'text-gray-600 hover:bg-gray-100'
              )}
            >
              <Icon size={18} />
              {label}
            </Link>
          ))}
          {employee?.is_admin && (
            <>
              <div className="px-3 pt-3 pb-1 text-xs text-gray-400 font-medium uppercase tracking-wide">관리자</div>
              {adminItems.map(({ to, icon: Icon, label }) => (
                <Link
                  key={to}
                  to={to}
                  className={clsx(
                    'flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors',
                    location.pathname === to
                      ? 'bg-blue-600 text-white'
                      : 'text-gray-600 hover:bg-gray-100'
                  )}
                >
                  <Icon size={18} />
                  {label}
                </Link>
              ))}
            </>
          )}
        </nav>

        {/* 로그아웃 */}
        <div className="p-3 border-t border-gray-100">
          <button
            onClick={handleLogout}
            className="flex items-center gap-3 px-3 py-2.5 w-full rounded-xl text-sm font-medium text-gray-500 hover:bg-red-50 hover:text-red-600 transition-colors"
          >
            <LogOut size={18} />
            로그아웃
          </button>
        </div>
      </aside>

      {/* 메인 콘텐츠 */}
      <main className="flex-1 flex flex-col">
        {/* 모바일 상단 헤더 */}
        <header className="md:hidden sticky top-0 bg-white border-b border-gray-100 px-4 py-3 flex items-center justify-between z-10">
          <div className="font-bold text-blue-600">AEM 경비관리</div>
          <button onClick={handleLogout} className="text-gray-500">
            <LogOut size={20} />
          </button>
        </header>

        <div className="flex-1 p-4 md:p-6 pb-20 md:pb-6">
          {children}
        </div>
      </main>

      {/* 모바일 하단 탭바 */}
      <nav className="md:hidden fixed bottom-0 left-0 right-0 bg-white border-t border-gray-200 flex justify-around py-2 z-10">
        {navItems.map(({ to, icon: Icon, label }) => (
          <Link
            key={to}
            to={to}
            className={clsx(
              'flex flex-col items-center gap-1 px-3 py-1 rounded-lg transition-colors',
              location.pathname === to ? 'text-blue-600' : 'text-gray-400'
            )}
          >
            <Icon size={22} />
            <span className="text-xs">{label}</span>
          </Link>
        ))}
      </nav>
    </div>
  )
}
