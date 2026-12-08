import { useEffect, useMemo, useState } from 'react'
import {
  UserPlus,
  Search,
  GraduationCap,
  RefreshCw,
  Users,
  LoaderCircle
} from 'lucide-react'

import './StudentManagement.css'
import { apiFetch } from '../api'

const initialForm = {
  person_code: '',
  full_name: '',
  department: '',
  class_name: ''
}

function StudentManagement() {
  const [students, setStudents] = useState([])
  const [form, setForm] = useState(initialForm)
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const [refreshKey, setRefreshKey] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    const loadStudents = async () => {
      try {
        const response = await apiFetch('/api/people/', {
          signal: controller.signal
        })
        const data = await response.json()
        if (!response.ok) {
          throw new Error(data.detail || 'Unable to load students.')
        }
        if (!controller.signal.aborted) {
          setStudents(data)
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
    loadStudents()
    return () => controller.abort()
  }, [refreshKey])
  const refreshStudents = () => {
    setLoading(true)
    setError('')
    setRefreshKey((key) => key + 1)
  }
  const filteredStudents = useMemo(() => {
    const term = search.trim().toLowerCase()

    if (!term) return students

    return students.filter((student) =>
      student.full_name.toLowerCase().includes(term) ||
      student.person_code.toLowerCase().includes(term)
    )
  }, [students, search])

  const handleChange = (event) => {
    const { name, value } = event.target

    setForm((previous) => ({
      ...previous,
      [name]: value
    }))
  }

  const handleSubmit = async (event) => {
    event.preventDefault()

    setError('')
    setMessage('')

    if (!form.person_code.trim() || !form.full_name.trim()) {
      setError('Student ID and full name are required.')
      return
    }

    setSubmitting(true)

    try {
      const response = await apiFetch('/api/people/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          person_code: form.person_code.trim(),
          full_name: form.full_name.trim(),
          department: form.department.trim() || null,
          class_name: form.class_name.trim() || null
        })
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Student registration failed.')
      }

      setMessage(`${data.full_name} registered successfully.`)
      setForm(initialForm)

      setLoading(true)
      setError('')
      setRefreshKey((key) => key + 1)
    } catch (err) {
      setError(err.message || 'Unable to register student.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="fl-student-page">

      <section className="fl-student-heading">
        <div>
          <span className="fl-eyebrow">STUDENT MANAGEMENT</span>
          <h2>Students</h2>
          <p>Register and manage student records.</p>
        </div>

        <div className="fl-student-heading-icon">
          <GraduationCap size={34} />
        </div>
      </section>

      <section className="fl-student-summary">
        <div className="fl-student-summary-icon">
          <Users size={23} />
        </div>

        <div>
          <span>Total Registered Students</span>
          <h3>{students.length}</h3>
        </div>
      </section>

      <section className="fl-panel fl-student-form-panel">
        <div className="fl-panel-heading">
          <div>
            <h3>Register New Student</h3>
            <p>Enter the student's basic information.</p>
          </div>
          <UserPlus size={22} />
        </div>

        <form className="fl-student-form" onSubmit={handleSubmit}>
          <div className="fl-student-fields">

            <label>
              Student ID *
              <input
                type="text"
                name="person_code"
                placeholder="Example: STU-001"
                value={form.person_code}
                onChange={handleChange}
                maxLength={50}
                required
              />
            </label>

            <label>
              Full Name *
              <input
                type="text"
                name="full_name"
                placeholder="Enter full name"
                value={form.full_name}
                onChange={handleChange}
                maxLength={150}
                required
              />
            </label>

            <label>
              Department
              <input
                type="text"
                name="department"
                placeholder="Example: Computer Science"
                value={form.department}
                onChange={handleChange}
                maxLength={100}
              />
            </label>

            <label>
              Class / Section
              <input
                type="text"
                name="class_name"
                placeholder="Example: 10-B"
                value={form.class_name}
                onChange={handleChange}
                maxLength={100}
              />
            </label>

          </div>

          <button
            type="submit"
            className="fl-student-submit"
            disabled={submitting}
          >
            {submitting
              ? <LoaderCircle size={18} className="fl-spin" />
              : <UserPlus size={18} />
            }
            {submitting ? 'Registering...' : 'Register Student'}
          </button>
        </form>

        {message && (
          <div className="fl-student-message fl-student-success">
            {message}
          </div>
        )}

        {error && (
          <div className="fl-student-message fl-student-error">
            {error}
          </div>
        )}
      </section>

      <section className="fl-panel fl-student-list-panel">
        <div className="fl-panel-heading">
          <div>
            <h3>Registered Students</h3>
            <p>View and search registered student records.</p>
          </div>

          <button
            type="button"
            className="fl-student-refresh"
            onClick={refreshStudents}
            disabled={loading}
            aria-label="Refresh students"
          >
            <RefreshCw size={17} />
          </button>
        </div>

        <div className="fl-student-search">
          <Search size={18} />
          <input
            type="search"
            placeholder="Search by student name or ID..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>

        {loading ? (
          <div className="fl-student-empty">
            <LoaderCircle size={27} className="fl-spin" />
            <p>Loading students...</p>
          </div>
        ) : error && students.length === 0 ? (
          <div className="fl-student-empty">
            <p>Could not load student records.</p>
          </div>
        ) : filteredStudents.length === 0 ? (
          <div className="fl-student-empty">
            <GraduationCap size={32} />
            <p>
              {search
                ? 'No students match your search.'
                : 'No students registered yet.'}
            </p>
          </div>
        ) : (
          <div className="fl-student-table-wrapper">
            <table className="fl-student-table">
              <thead>
                <tr>
                  <th>Student ID</th>
                  <th>Full Name</th>
                  <th>Department</th>
                  <th>Class / Section</th>
                  <th>Status</th>
                </tr>
              </thead>

              <tbody>
                {filteredStudents.map((student) => (
                  <tr key={student.id}>
                    <td>{student.person_code}</td>
                    <td>{student.full_name}</td>
                    <td>{student.department || '—'}</td>
                    <td>{student.class_name || '—'}</td>
                    <td>
                      <span className={
                        student.is_active
                          ? 'fl-student-status active'
                          : 'fl-student-status inactive'
                      }>
                        {student.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

    </div>
  )
}

export default StudentManagement
