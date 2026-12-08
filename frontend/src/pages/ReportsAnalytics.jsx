import { useEffect, useState } from 'react'
import {
  CalendarDays,
  ChartNoAxesCombined,
  ClipboardList,
  GraduationCap,
  RefreshCw,
  LoaderCircle,
  Users,
  UserCheck,
  UserX
} from 'lucide-react'

import './ReportsAnalytics.css'
import { apiFetch } from '../api'

function formatDate(value) {
  if (!value) return '—'

  const [year, month, day] = value.split('-')
  return `${day}-${month}-${year}`
}

function ReportsAnalytics() {
  const [summary, setSummary] = useState(null)
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [appliedStartDate, setAppliedStartDate] = useState('')
  const [appliedEndDate, setAppliedEndDate] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    const loadSummary = async () => {
      try {
        const params = new URLSearchParams()
        if (appliedStartDate) {
          params.append('start_date', appliedStartDate)
        }
        if (appliedEndDate) {
          params.append('end_date', appliedEndDate)
        }
        const query = params.toString()
        const response = await apiFetch(
          `/api/reports/summary${query ? `?${query}` : ''}`,
          { signal: controller.signal }
        )
        const data = await response.json()
        if (!response.ok) {
          throw new Error(data.detail || 'Unable to load reports.')
        }
        if (!controller.signal.aborted) {
          setSummary(data)
          setError('')
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(err.message || 'Unable to connect to the backend.')
          setSummary(null)
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false)
        }
      }
    }
    loadSummary()
    return () => controller.abort()
  }, [appliedStartDate, appliedEndDate, refreshKey])
  const applyFilters = () => {
    setLoading(true)
    setError('')
    setAppliedStartDate(startDate)
    setAppliedEndDate(endDate)
  }
  const clearFilters = () => {
    setStartDate('')
    setEndDate('')
    setLoading(true)
    setError('')
    setAppliedStartDate('')
    setAppliedEndDate('')
  }
  const refreshSummary = () => {
    setLoading(true)
    setError('')
    setRefreshKey((key) => key + 1)
  }
  const daily = summary?.daily || []
  const byClass = summary?.by_class || []
  const bySource = summary?.by_source || { manual: 0, automatic: 0 }

  const maxDailyTotal = Math.max(
    1,
    ...daily.map((item) => Number(item.total) || 0)
  )
  const dailyAxisStepCount = Math.min(maxDailyTotal, 4)

  const dailyAxisTicks = Array.from(
    { length: dailyAxisStepCount + 1 },
    (_, index) =>
      Math.round((maxDailyTotal / dailyAxisStepCount) * index)
  )

  const maxClassTotal = Math.max(
    1,
    ...byClass.map((item) => Number(item.total) || 0)
  )

  const chartWidth = 720
  const chartHeight = 230
  const chartPadding = { left: 42, right: 18, top: 16, bottom: 38 }
  const plotWidth = chartWidth - chartPadding.left - chartPadding.right
  const plotHeight = chartHeight - chartPadding.top - chartPadding.bottom
  const pointStep = daily.length > 1 ? plotWidth / (daily.length - 1) : 0

  const dailyPoints = daily.map((item, index) => {
    const x = chartPadding.left + (daily.length > 1 ? index * pointStep : plotWidth / 2)
    const value = Number(item.total) || 0
    const y = chartPadding.top + plotHeight - (value / maxDailyTotal) * plotHeight
    return { x, y, value, date: item.date }
  })

  const dailyLine = dailyPoints
    .map((point, index) => `${index === 0 ? 'M' : 'L'} ${point.x} ${point.y}`)
    .join(' ')
  const areaPath = dailyPoints.length
    ? `${dailyLine} L ${dailyPoints[dailyPoints.length - 1].x} ${chartPadding.top + plotHeight} L ${dailyPoints[0].x} ${chartPadding.top + plotHeight} Z`
    : ''

  const recordedRate =
    summary?.recorded_status_rate === null ||
    summary?.recorded_status_rate === undefined
      ? 'N/A'
      : `${Number(summary.recorded_status_rate).toFixed(1)}%`

  const kpis = [
    {
      label: 'Total Students',
      value: summary?.total_students ?? 0,
      note: 'Active student accounts',
      icon: Users
    },
    {
      label: 'Total Records',
      value: summary?.total_records ?? 0,
      note: 'Recorded attendance',
      icon: ClipboardList
    },
    {
      label: 'Present',
      value: summary?.present_count ?? 0,
      note: 'Recorded present status',
      icon: UserCheck
    },
    {
      label: 'Absent',
      value: summary?.absent_count ?? 0,
      note: 'Recorded absent status',
      icon: UserX
    }
  ]

  return (
    <div className="fl-reports-page">
      <section className="fl-reports-heading">
        <div>
          <span className="fl-eyebrow">REPORTS & ANALYTICS</span>
          <h2>Attendance Reports</h2>
          <p>Review student attendance trends and recorded status.</p>
        </div>
        <div className="fl-reports-heading-icon">
          <ChartNoAxesCombined size={34} />
        </div>
      </section>

      <section className="fl-reports-filters fl-panel">
        <div className="fl-reports-filter-fields">
          <label className="fl-reports-date-filter">
            <CalendarDays size={17} />
            <span>From</span>
            <input
              type="date"
              value={startDate}
              max={endDate || undefined}
              onChange={(event) => setStartDate(event.target.value)}
            />
          </label>

          <label className="fl-reports-date-filter">
            <CalendarDays size={17} />
            <span>To</span>
            <input
              type="date"
              value={endDate}
              min={startDate || undefined}
              onChange={(event) => setEndDate(event.target.value)}
            />
          </label>
        </div>

        <div className="fl-reports-filter-actions">
          <button type="button" className="fl-reports-apply" onClick={applyFilters} disabled={loading}>
            Apply Filters
          </button>
          <button type="button" className="fl-reports-clear" onClick={clearFilters} disabled={loading}>
            Clear Filters
          </button>
          <button
            type="button"
            className="fl-reports-refresh"
            onClick={refreshSummary}
            disabled={loading}
            aria-label="Refresh reports"
          >
            <RefreshCw size={17} />
          </button>
        </div>
      </section>

      {error && (
        <div className="fl-reports-error" role="alert">
          {error}
        </div>
      )}

      {loading ? (
        <section className="fl-reports-loading fl-panel">
          <LoaderCircle size={27} className="fl-spin" />
          <p>Loading report data...</p>
        </section>
      ) : error ? (
        <section className="fl-reports-empty fl-panel">
          <ChartNoAxesCombined size={34} />
          <p>Could not load reports.</p>
        </section>
      ) : !summary ? (
        <section className="fl-reports-empty fl-panel">
          <ChartNoAxesCombined size={34} />
          <p>No report data available yet.</p>
        </section>
      ) : (
        <>
          <section className="fl-reports-kpis">
            {kpis.map((kpi) => {
              const Icon = kpi.icon

              return (
                <article className="fl-stat-card" key={kpi.label}>
                  <div className="fl-stat-top">
                    <span>{kpi.label}</span>
                    <Icon size={21} />
                  </div>
                  <h3>{kpi.value}</h3>
                  <p>{kpi.note}</p>
                </article>
              )
            })}
          </section>

          <section className="fl-reports-status fl-panel">
            <div className="fl-reports-status-icon">
              <ChartNoAxesCombined size={22} />
            </div>
            <div>
              <span>Recorded Status Rate</span>
              <h3>{recordedRate}</h3>
            </div>
            <p>Present ÷ (Present + explicitly recorded Absent)</p>
          </section>

          <section className="fl-reports-grid">
            <article className="fl-panel fl-reports-chart-panel">
              <div className="fl-panel-heading">
                <div>
                  <h3>Daily Attendance Records</h3>
                  <p>Recorded attendance for each date</p>
                </div>
                <CalendarDays size={21} />
              </div>

              {daily.length === 0 ? (
                <div className="fl-reports-empty-chart">
                  <ClipboardList size={30} />
                  <p>No daily attendance records match this report.</p>
                </div>
              ) : (
                <div className="fl-reports-daily-chart">
                  <svg viewBox={`0 0 ${chartWidth} ${chartHeight}`} role="img" aria-label="Daily attendance records chart">
                    {dailyAxisTicks.map((value) => {
                      const y =
                        chartPadding.top +
                        plotHeight -
                        (value / maxDailyTotal) * plotHeight

                      return (
                        <g key={value}>
                          <line
                            x1={chartPadding.left}
                            y1={y}
                            x2={chartPadding.left + plotWidth}
                            y2={y}
                            className="fl-reports-chart-grid"
                          />
                          <text
                            x={chartPadding.left - 8}
                            y={y + 4}
                            textAnchor="end"
                            className="fl-reports-chart-label"
                          >
                            {value}
                          </text>
                        </g>
                      )
                    })}

                    {areaPath && <path d={areaPath} className="fl-reports-chart-area" />}
                    {dailyLine && <path d={dailyLine} className="fl-reports-chart-line" />}

                    {dailyPoints.map((point, index) => (
                      <g key={point.date}>
                        <circle cx={point.x} cy={point.y} r="4" className="fl-reports-chart-point" />
                        {daily.length === 1 && (
                          <text
                            x={point.x}
                            y={Math.max(point.y - 12, chartPadding.top + 12)}
                            textAnchor="middle"
                            className="fl-reports-chart-label"
                          >
                            {point.value}
                          </text>
                        )}
                        {(daily.length <= 8 || index % Math.ceil(daily.length / 8) === 0) && (
                          <text
                            x={point.x}
                            y={chartHeight - 11}
                            textAnchor="middle"
                            className="fl-reports-chart-label"
                          >
                            {formatDate(point.date)}
                          </text>
                        )}
                      </g>
                    ))}
                  </svg>
                </div>
              )}
            </article>

            <article className="fl-panel fl-reports-class-panel">
              <div className="fl-panel-heading">
                <div>
                  <h3>Class-wise Attendance</h3>
                  <p>Recorded status by class</p>
                </div>
                <GraduationCap size={21} />
              </div>

              {byClass.length === 0 ? (
                <div className="fl-reports-empty-chart">
                  <GraduationCap size={30} />
                  <p>No class-wise records available.</p>
                </div>
              ) : (
                <div className="fl-reports-class-bars">
                  {byClass.map((item) => {
                    const total = Number(item.total) || 0
                    const present = Number(item.present) || 0
                    const absent = Number(item.absent) || 0
                    const width = `${(total / maxClassTotal) * 100}%`
                    const presentWidth = total > 0 ? `${(present / total) * 100}%` : '0%'

                    return (
                      <div className="fl-reports-class-row" key={item.class_name || 'Unassigned'}>
                        <div className="fl-reports-class-title">
                          <span>{item.class_name || 'Unassigned'}</span>
                          <strong>{total}</strong>
                        </div>
                        <div className="fl-reports-class-track" style={{ width }}>
                          <span
                            className="fl-reports-class-present"
                            style={{ width: presentWidth }}
                          />
                          {absent > 0 && (
                            <span
                              className="fl-reports-class-absent"
                              style={{ width: `${(absent / total) * 100}%` }}
                            />
                          )}
                        </div>
                        <div className="fl-reports-class-values">
                          <span>Present {present}</span>
                          <span>Absent {absent}</span>
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}
            </article>
          </section>

          <section className="fl-panel fl-reports-source-panel">
            <div className="fl-panel-heading">
              <div>
                <h3>Attendance Sources</h3>
                <p>How recorded attendance was added</p>
              </div>
            </div>
            <div className="fl-reports-source-grid">
              <article>
                <span>Manual</span>
                <strong>{Number(bySource.manual) || 0}</strong>
              </article>
              <article>
                <span>Automatic</span>
                <strong>{Number(bySource.automatic) || 0}</strong>
              </article>
            </div>
          </section>
        </>
      )}
    </div>
  )
}

export default ReportsAnalytics
