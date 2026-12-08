import { useEffect, useState } from 'react'
import {
  LayoutDashboard,
  GraduationCap,
  Users,
  ScanFace,
  ClipboardList,
  ChartNoAxesCombined,
  Settings,
  LogOut,
  Bell,
  Search,
  UserPlus,
  Camera,
  ArrowUpRight,
  Clock3,
  LoaderCircle,
  Menu,
  X
} from 'lucide-react'

import FaceRecognition from './FaceRecognition'
import StudentManagement from './StudentManagement'
import AttendanceRecords from './AttendanceRecords'
import ReportsAnalytics from './ReportsAnalytics'
import '../Dashboard.css'
import { apiFetch } from '../api'

const navigation = [
  { label: 'Dashboard', icon: LayoutDashboard },
  { label: 'Student Management', icon: GraduationCap },
  { label: 'Face Recognition', icon: ScanFace },
  { label: 'Attendance Records', icon: ClipboardList },
  { label: 'Reports & Analytics', icon: ChartNoAxesCombined },
  { label: 'Settings', icon: Settings }
]

function getLocalDateString(date = new Date()) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')

  return `${year}-${month}-${day}`
}

function isValidSummary(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data)) {
    return false
  }

  const countFields = [
    'total_students',
    'total_records',
    'present_count',
    'absent_count'
  ]

  return countFields.every(
    (field) => Number.isFinite(data[field]) && data[field] >= 0
  ) && (
    data.recorded_status_rate === null ||
    (
      Number.isFinite(data.recorded_status_rate) &&
      data.recorded_status_rate >= 0
    )
  )
}

function isValidAttendance(data) {
  return Array.isArray(data) && data.every((record) =>
    record &&
    typeof record === 'object' &&
    typeof record.full_name === 'string' &&
    typeof record.person_code === 'string' &&
    (typeof record.class_name === 'string' || record.class_name === null) &&
    typeof record.status === 'string' &&
    (typeof record.check_in_time === 'string' || record.check_in_time === null)
  )
}

function formatCheckInTime(value) {
  if (!value) return '—'

  const time = new Date(value)
  if (Number.isNaN(time.getTime())) return '—'

  return time.toLocaleTimeString([], {
    hour: 'numeric',
    minute: '2-digit'
  })
}

function Dashboard({ onLogout }) {
  const [activePage, setActivePage] = useState('Dashboard')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [summary, setSummary] = useState(null)
  const [attendanceRecords, setAttendanceRecords] = useState([])
  const [summaryLoading, setSummaryLoading] = useState(true)
  const [attendanceLoading, setAttendanceLoading] = useState(true)
  const [summaryError, setSummaryError] = useState('')
  const [attendanceError, setAttendanceError] = useState('')

  useEffect(() => {
    if (activePage !== 'Dashboard') return undefined

    const controller = new AbortController()
    const today = getLocalDateString()
    const params = new URLSearchParams({
      start_date: today,
      end_date: today
    })


    const loadSummary = async () => {
      try {
        const response = await apiFetch(
          `/api/reports/summary?${params.toString()}`,
          { signal: controller.signal }
        )
        const data = await response.json()

        if (!response.ok) {
          const detail = typeof data?.detail === 'string' ? data.detail : null
          throw new Error(detail || 'Unable to load today’s summary.')
        }

        if (!isValidSummary(data)) {
          throw new Error('The reports API returned invalid summary data.')
        }

        if (!controller.signal.aborted) {
          setSummaryError('')
          setSummary(data)
        }
      } catch (error) {
        if (!controller.signal.aborted) {
          setSummaryError(error.message || 'Unable to load today’s summary.')
          setSummary(null)
        }
      } finally {
        if (!controller.signal.aborted) {
          setSummaryLoading(false)
        }
      }
    }

    const loadAttendance = async () => {
      try {
        const response = await apiFetch(
          `/api/attendance/?${params.toString()}`,
          { signal: controller.signal }
        )
        const data = await response.json()

        if (!response.ok) {
          const detail = typeof data?.detail === 'string' ? data.detail : null
          throw new Error(detail || 'Unable to load recent attendance.')
        }

        if (!isValidAttendance(data)) {
          throw new Error('The attendance API returned invalid records.')
        }

        if (!controller.signal.aborted) {
          setAttendanceError('')
          setAttendanceRecords(data)
        }
      } catch (error) {
        if (!controller.signal.aborted) {
          setAttendanceError(error.message || 'Unable to load recent attendance.')
          setAttendanceRecords([])
        }
      } finally {
        if (!controller.signal.aborted) {
          setAttendanceLoading(false)
        }
      }
    }

    loadSummary()
    loadAttendance()

    return () => controller.abort()
  }, [activePage])

  const stats = [
    {
      label: 'Total Registered',
      value: summary?.total_students,
      note: 'Active registered students',
      icon: Users
    },
    {
      label: 'Present Today',
      value: summary?.present_count,
      note: 'Recorded present statuses',
      icon: ClipboardList
    },
    {
      label: 'Absent Today',
      value: summary?.absent_count,
      note: 'Recorded absent statuses',
      icon: Clock3
    },
    {
      label: 'Attendance Rate',
      value: summary?.recorded_status_rate === null
        ? '--'
        : `${summary?.recorded_status_rate?.toFixed(1)}%`,
      note: 'Recorded-status rate',
      icon: ChartNoAxesCombined
    }
  ]
  const presentCount = summary?.present_count ?? 0
  const absentCount = summary?.absent_count ?? 0
  const recordedCount = presentCount + absentCount
  const presentPercentage = recordedCount > 0
    ? (presentCount / recordedCount) * 100
    : 0
  const recentRecords = attendanceRecords.slice(0, 5)

  const renderPage = () => {
    if (activePage === 'Student Management') {
      return <StudentManagement />
    }

    if (activePage === 'Face Recognition') {
      return <FaceRecognition />
    }

    if (activePage === 'Attendance Records') {
      return <AttendanceRecords />
    }

    if (activePage === 'Reports & Analytics') {
      return <ReportsAnalytics />
    }

    if (activePage === 'Dashboard') {
      return (
        <>
          <section className="fl-welcome">
            <div>
              <span className="fl-eyebrow">ATTENDANCE OVERVIEW</span>
              <h2>Welcome to FaceLog AI</h2>
              <p>Manage student attendance from one place.</p>
            </div>
            <div className="fl-welcome-icon">
              <ScanFace size={42} />
            </div>
          </section>

          <section className="fl-stats-grid">
            {stats.map((item) => {
              const Icon = item.icon

              return (
                <article className="fl-stat-card" key={item.label}>
                  <div className="fl-stat-top">
                    <span>{item.label}</span>
                    <Icon size={21} />
                  </div>
                  <h3>
                    {summaryLoading ? (
                      <LoaderCircle size={22} className="fl-dashboard-spinner" />
                    ) : summaryError ? (
                      '—'
                    ) : (
                      item.value
                    )}
                  </h3>
                  <p>{item.note}</p>
                </article>
              )
            })}
          </section>

          <section className="fl-content-grid">
            <article className="fl-panel fl-attendance-panel">
              <div className="fl-panel-heading">
                <div>
                  <h3>Attendance Overview</h3>
                  <p>Today’s recorded attendance statuses</p>
                </div>
                <ChartNoAxesCombined size={22} />
              </div>
              {summaryLoading ? (
                <div className="fl-dashboard-state">
                  <LoaderCircle size={24} className="fl-dashboard-spinner" />
                  <p>Loading today’s attendance...</p>
                </div>
              ) : summaryError ? (
                <div className="fl-dashboard-state fl-dashboard-error" role="alert">
                  <p>{summaryError}</p>
                </div>
              ) : summary ? (
                <div className="fl-attendance-overview">
                  <div className="fl-attendance-counts">
                    <div className="fl-attendance-count fl-present-count">
                      <span>Present</span>
                      <strong>{presentCount}</strong>
                    </div>
                    <div className="fl-attendance-count fl-absent-count">
                      <span>Absent</span>
                      <strong>{absentCount}</strong>
                    </div>
                  </div>
                  <div
                    className="fl-attendance-progress"
                    role="progressbar"
                    aria-label="Present share of recorded attendance"
                    aria-valuemin={0}
                    aria-valuemax={100}
                    aria-valuenow={presentPercentage}
                  >
                    {recordedCount > 0 && (
                      <>
                        <span
                          className="fl-attendance-progress-present"
                          style={{ width: `${presentPercentage}%` }}
                        />
                        <span
                          className="fl-attendance-progress-absent"
                          style={{ width: `${100 - presentPercentage}%` }}
                        />
                      </>
                    )}
                  </div>
                  <p className="fl-attendance-progress-note">
                    {recordedCount} recorded {recordedCount === 1 ? 'status' : 'statuses'}
                  </p>
                </div>
              ) : null}
            </article>

            <article className="fl-panel">
              <div className="fl-panel-heading">
                <div>
                  <h3>Quick Actions</h3>
                  <p>Common tasks</p>
                </div>
                <ArrowUpRight size={22} />
              </div>

              <button className="fl-action-button" onClick={() => setActivePage('Student Management')}>
                <UserPlus size={19} />
                Register Student
                <ArrowUpRight size={16} />
              </button>

              <button className="fl-action-button" onClick={() => setActivePage('Face Recognition')}>
                <Camera size={19} />
                Open Face Recognition
                <ArrowUpRight size={16} />
              </button>
            </article>
          </section>

          <section className="fl-panel fl-recent-panel">
            <div className="fl-panel-heading">
              <div>
                <h3>Recent Attendance</h3>
                <p>Latest student records</p>
              </div>
              <button onClick={() => setActivePage('Attendance Records')}>
                View all <ArrowUpRight size={15} />
              </button>
            </div>
            {attendanceLoading ? (
              <div className="fl-dashboard-state">
                <LoaderCircle size={24} className="fl-dashboard-spinner" />
                <p>Loading recent attendance...</p>
              </div>
            ) : attendanceError ? (
              <div className="fl-dashboard-state fl-dashboard-error" role="alert">
                <p>{attendanceError}</p>
              </div>
            ) : recentRecords.length === 0 ? (
              <div className="fl-empty-state fl-recent-empty">
                <Clock3 size={32} />
                <p>No attendance records for today.</p>
              </div>
            ) : (
              <div className="fl-recent-list">
                {recentRecords.map((record, index) => (
                  <article
                    className="fl-recent-row"
                    key={record.id ?? `${record.person_code}-${index}`}
                  >
                    <div className="fl-recent-student">
                      <strong>{record.full_name}</strong>
                      <span>{record.person_code}</span>
                    </div>
                    <span className="fl-recent-class">
                      {record.class_name || '—'}
                    </span>
                    <span className={`fl-recent-status ${record.status.toLowerCase()}`}>
                      {record.status}
                    </span>
                    <span className="fl-recent-time">
                      <Clock3 size={14} />
                      {formatCheckInTime(record.check_in_time)}
                    </span>
                  </article>
                ))}
              </div>
            )}
          </section>
        </>
      )
    }

    return (
      <section className="fl-panel fl-placeholder">
        <div className="fl-placeholder-icon">
          {(() => {
            const item = navigation.find((nav) => nav.label === activePage)
            const Icon = item?.icon || Settings
            return <Icon size={36} />
          })()}
        </div>
        <h2>{activePage}</h2>
        <p>This section will be implemented and connected to the FaceLog AI backend in the next development steps.</p>
      </section>
    )
  }

  return (
    <div className="fl-layout">
      {sidebarOpen && (
        <button
          className="fl-sidebar-backdrop"
          aria-label="Close navigation"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside className={`fl-sidebar ${sidebarOpen ? 'fl-sidebar-open' : ''}`}>
        <div className="fl-brand">
          <div className="fl-brand-icon"><ScanFace size={25} /></div>
          <div>
            <h1>FaceLog <span>AI</span></h1>
            <p>ATTENDANCE MANAGEMENT</p>
          </div>
          <button className="fl-close-menu" onClick={() => setSidebarOpen(false)} aria-label="Close menu">
            <X size={20} />
          </button>
        </div>

        <div className="fl-nav-label">MAIN MENU</div>

        <nav className="fl-navigation">
          {navigation.map((item) => {
            const Icon = item.icon

            return (
              <button
                key={item.label}
                className={`fl-nav-item ${activePage === item.label ? 'fl-nav-active' : ''}`}
                onClick={() => {
                  setActivePage(item.label)
                  setSidebarOpen(false)
                }}
              >
                <Icon size={19} />
                <span>{item.label}</span>
              </button>
            )
          })}
        </nav>

        <div className="fl-sidebar-bottom">
          <button className="fl-nav-item fl-logout" onClick={onLogout}>
            <LogOut size={19} />
            <span>Logout</span>
          </button>
          <div className="fl-sidebar-version">FaceLog AI · Version 1.0</div>
        </div>
      </aside>

      <main className="fl-main">
        <header className="fl-topbar">
          <div className="fl-topbar-left">
            <button className="fl-menu-button" onClick={() => setSidebarOpen(true)} aria-label="Open menu">
              <Menu size={23} />
            </button>
            <div>
              <span className="fl-breadcrumb">FaceLog AI /</span>
              <strong>{activePage}</strong>
            </div>
          </div>

          <div className="fl-topbar-right">
            <div className="fl-search">
              <Search size={17} />
              <input type="search" placeholder="Search..." aria-label="Search" />
            </div>
            <button className="fl-notification" aria-label="Notifications">
              <Bell size={20} />
              <span />
            </button>
            <div className="fl-admin-avatar">A</div>
          </div>
        </header>

        <div className="fl-page-content">
          {renderPage()}
        </div>
      </main>
    </div>
  )
}

export default Dashboard
