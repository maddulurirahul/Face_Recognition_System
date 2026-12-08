import { useEffect, useMemo, useState } from 'react'
import {
  ClipboardList,
  Search,
  RefreshCw,
  LoaderCircle,
  CalendarDays,
  Clock3,
  GraduationCap
} from 'lucide-react'

import './AttendanceRecords.css'
import { apiFetch } from '../api'

function formatDate(value) {
  if (!value) return '—'

  const [year, month, day] = value.split('-')
  return `${day}-${month}-${year}`
}

function formatTime(value) {
  if (!value) return '—'

  const time = value.split('T')[1] || value
  const [hours, minutes] = time.split(':')

  if (hours === undefined || minutes === undefined) return value

  const hour = Number(hours)
  const period = hour >= 12 ? 'PM' : 'AM'
  const displayHour = hour % 12 || 12

  return `${displayHour}:${minutes} ${period}`
}

function AttendanceRecords() {
  const [records, setRecords] = useState([])
  const [search, setSearch] = useState('')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [studentCode, setStudentCode] = useState('')
  const [attendanceDate, setAttendanceDate] = useState('')
  const [attendanceStatus, setAttendanceStatus] = useState('Present')
  const [submitting, setSubmitting] = useState(false)
  const [updatingId, setUpdatingId] = useState(null)
  const [actionError, setActionError] = useState('')
  const [actionMessage, setActionMessage] = useState('')

  const [refreshKey, setRefreshKey] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    const loadAttendance = async () => {
      try {
        const params = new URLSearchParams()
        if (startDate) params.append('start_date', startDate)
        if (endDate) params.append('end_date', endDate)
        const query = params.toString()
        const url = `/api/attendance/${query ? `?${query}` : ''}`
        const response = await apiFetch(url, {
          signal: controller.signal
        })
        const data = await response.json()
        if (!response.ok) {
          throw new Error(data.detail || 'Unable to load attendance records.')
        }
        if (!controller.signal.aborted) {
          setRecords(data)
          setError('')
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(err.message || 'Unable to connect to the backend.')
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false)
        }
      }
    }
    loadAttendance()
    return () => controller.abort()
  }, [startDate, endDate, refreshKey])
  const refreshAttendance = () => {
    setLoading(true)
    setError('')
    setRefreshKey((key) => key + 1)
  }
  const handleStartDateChange = (event) => {
    setLoading(true)
    setError('')
    setStartDate(event.target.value)
  }
  const handleEndDateChange = (event) => {
    setLoading(true)
    setError('')
    setEndDate(event.target.value)
  }
  const filteredRecords = useMemo(() => {
    const term = search.trim().toLowerCase()

    if (!term) return records

    return records.filter((record) =>
      (record.full_name || '').toLowerCase().includes(term) ||
      (record.person_code || '').toLowerCase().includes(term) ||
      (record.class_name || '').toLowerCase().includes(term)
    )
  }, [records, search])

  const clearFilters = () => {
    setSearch('')
    setLoading(true)
    setError('')
    setStartDate('')
    setEndDate('')
  }

  const handleMarkAttendance = async (event) => {
    event.preventDefault()
    setSubmitting(true)
    setActionError('')
    setActionMessage('')

    try {
      const body = {
        person_code: studentCode.trim(),
        status: attendanceStatus,
        ...(attendanceDate ? { attendance_date: attendanceDate } : {})
      }
      const response = await apiFetch('/api/attendance/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      })
      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to record attendance.')
      }

      setStudentCode('')
      setActionMessage('Student attendance recorded.')
      setLoading(true)
      setRefreshKey((key) => key + 1)
    } catch (err) {
      setActionError(err.message || 'Unable to record attendance.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleStatusUpdate = async (recordId, status) => {
    setUpdatingId(recordId)
    setActionError('')
    setActionMessage('')

    try {
      const response = await apiFetch(`/api/attendance/${recordId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status })
      })
      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to update attendance status.')
      }

      setRecords((current) =>
        current.map((record) => record.id === recordId ? data : record)
      )
      setActionMessage('Attendance status updated.')
    } catch (err) {
      setActionError(err.message || 'Unable to update attendance status.')
    } finally {
      setUpdatingId(null)
    }
  }

  return (
    <div className="fl-attendance-page">

      <section className="fl-attendance-heading">
        <div>
          <span className="fl-eyebrow">STUDENT ATTENDANCE</span>
          <h2>Attendance Records</h2>
          <p>View and search student attendance history.</p>
        </div>

        <div className="fl-attendance-heading-icon">
          <ClipboardList size={34} />
        </div>
      </section>

      <section className="fl-attendance-summary">
        <div className="fl-attendance-summary-icon">
          <GraduationCap size={23} />
        </div>

        <div>
          <span>Total Attendance Records</span>
          <h3>{records.length}</h3>
        </div>
      </section>

      <section className="fl-panel fl-attendance-list-panel">

        <form
          className="fl-attendance-manual-form"
          onSubmit={handleMarkAttendance}
        >
          <div className="fl-attendance-manual-heading">
            <div>
              <h3>Record Student Attendance</h3>
              <p>Authorized administrators can record or correct student status.</p>
            </div>
          </div>
          <div className="fl-attendance-manual-fields">
            <label>
              Student ID
              <input
                type="text"
                value={studentCode}
                onChange={(event) => setStudentCode(event.target.value)}
                maxLength={50}
                required
              />
            </label>
            <label>
              Attendance date
              <input
                type="date"
                value={attendanceDate}
                onChange={(event) => setAttendanceDate(event.target.value)}
              />
            </label>
            <label>
              Status
              <select
                className="fl-attendance-status-select"
                value={attendanceStatus}
                onChange={(event) => setAttendanceStatus(event.target.value)}
              >
                <option value="Present">Present</option>
                <option value="Absent">Absent</option>
              </select>
            </label>
            <button type="submit" disabled={submitting}>
              {submitting ? 'Recording...' : 'Record Attendance'}
            </button>
          </div>
          <p className="fl-attendance-date-help">
            Leave the date blank to use the current UTC date.
          </p>
        </form>

        {actionError && (
          <div className="fl-student-message fl-student-error" role="alert">
            {actionError}
          </div>
        )}
        {actionMessage && (
          <div className="fl-attendance-action-success" role="status">
            {actionMessage}
          </div>
        )}

        <div className="fl-panel-heading">
          <div>
            <h3>Attendance History</h3>
            <p>Browse recorded student attendance.</p>
          </div>

          <button
            type="button"
            className="fl-attendance-refresh"
            onClick={refreshAttendance}
            disabled={loading}
            aria-label="Refresh attendance records"
          >
            <RefreshCw size={17} />
          </button>
        </div>

        <div className="fl-attendance-filters">

          <div className="fl-student-search">
            <Search size={18} />
            <input
              type="search"
              placeholder="Search student name, ID or class..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </div>

          <label className="fl-attendance-date-filter">
            <CalendarDays size={17} />
            <span>From</span>
            <input
              type="date"
              value={startDate}
              max={endDate || undefined}
              onChange={handleStartDateChange}
            />
          </label>

          <label className="fl-attendance-date-filter">
            <CalendarDays size={17} />
            <span>To</span>
            <input
              type="date"
              value={endDate}
              min={startDate || undefined}
              onChange={handleEndDateChange}
            />
          </label>

          <button
            type="button"
            className="fl-attendance-clear"
            onClick={clearFilters}
          >
            Clear Filters
          </button>

        </div>

        {error && (
          <div className="fl-student-message fl-student-error">
            {error}
          </div>
        )}

        {loading ? (
          <div className="fl-student-empty">
            <LoaderCircle size={27} className="fl-spin" />
            <p>Loading attendance records...</p>
          </div>
        ) : error && records.length === 0 ? (
          <div className="fl-student-empty">
            <p>Could not load attendance records.</p>
          </div>
        ) : filteredRecords.length === 0 ? (
          <div className="fl-student-empty">
            <ClipboardList size={32} />
            <p>
              {search || startDate || endDate
                ? 'No attendance records match your filters.'
                : 'No attendance records available yet.'}
            </p>
          </div>
        ) : (
          <div className="fl-student-table-wrapper">
            <table className="fl-student-table">
              <thead>
                <tr>
                  <th>Student ID</th>
                  <th>Student Name</th>
                  <th>Class</th>
                  <th>Attendance Date</th>
                  <th>Check-in (UTC)</th>
                  <th>Correct status</th>
                  <th>Source</th>
                </tr>
              </thead>

              <tbody>
                {filteredRecords.map((record) => (
                  <tr key={record.id}>
                    <td>{record.person_code}</td>
                    <td>{record.full_name}</td>
                    <td>{record.class_name || '—'}</td>
                    <td>{formatDate(record.attendance_date)}</td>
                    <td>
                      <span className="fl-attendance-time">
                        <Clock3 size={14} />
                        {formatTime(record.check_in_time)}
                      </span>
                    </td>
                    <td>
                      <select
                        className="fl-attendance-status-select"
                        value={record.status}
                        onChange={(event) =>
                          handleStatusUpdate(record.id, event.target.value)
                        }
                        disabled={updatingId === record.id}
                        aria-label={`Update status for ${record.person_code}`}
                      >
                        <option value="Present">Present</option>
                        <option value="Absent">Absent</option>
                      </select>
                    </td>
                    <td className="fl-attendance-source">
                      {record.source || '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {!loading && !error && filteredRecords.length > 0 && (
          <p className="fl-attendance-count">
            Showing {filteredRecords.length} of {records.length} records
          </p>
        )}

      </section>
    </div>
  )
}

export default AttendanceRecords
