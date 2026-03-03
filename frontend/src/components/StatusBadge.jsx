import React from 'react'

const STATUS_CONFIG = {
  READY: { label: '미처리', cls: 'badge-ready' },
  PENDING: { label: '처리중', cls: 'badge-pending' },
  SUBMITTED: { label: '상신완료', cls: 'badge-submitted' },
  APPROVED: { label: '승인완료', cls: 'badge-approved' },
  REJECTED: { label: '반려', cls: 'badge-rejected' },
  BATCH_READY: { label: '배치대기', cls: 'badge-pending' },
}

export default function StatusBadge({ status }) {
  const config = STATUS_CONFIG[status] || { label: status, cls: 'badge-ready' }
  return <span className={config.cls}>{config.label}</span>
}
