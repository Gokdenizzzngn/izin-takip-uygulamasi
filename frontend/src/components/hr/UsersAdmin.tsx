import { useQuery } from '@tanstack/react-query'
import { type FormEvent, useState } from 'react'
import { api } from '../../api/endpoints'
import { keys, useAdminMutation } from '../../api/queries'
import { ROLE_LABELS, type Role, type UserAdmin } from '../../api/types'
import { ErrorText, Loading } from '../common'

const ROLES = Object.keys(ROLE_LABELS) as Role[]

function ManagerSelect({
  users,
  value,
  onChange,
  excludeId,
}: {
  users: UserAdmin[]
  value: number | null
  onChange: (id: number | null) => void
  excludeId?: number
}) {
  // Only active managers / HR can be assigned as a manager (SPEC §3).
  const options = users.filter((u) => u.is_active && u.role !== 'EMPLOYEE' && u.id !== excludeId)
  // The current manager may no longer be assignable (deactivated / demoted while this user was
  // inactive). Still show who it is: otherwise the select would silently read "Yok".
  const current = users.find((u) => u.id === value)
  const stale = current && !options.includes(current) ? current : null
  return (
    <select
      value={value ?? ''}
      onChange={(e) => onChange(e.target.value ? Number(e.target.value) : null)}
    >
      <option value="">— Yok (doğrudan İK) —</option>
      {stale && (
        <option value={stale.id} disabled>
          {stale.full_name} ({stale.is_active ? `${ROLE_LABELS[stale.role]}, atanamaz` : 'pasif'})
        </option>
      )}
      {options.map((u) => (
        <option key={u.id} value={u.id}>
          {u.full_name} ({ROLE_LABELS[u.role]})
        </option>
      ))}
    </select>
  )
}

function CreateUserForm({ users }: { users: UserAdmin[] }) {
  const empty = {
    email: '',
    full_name: '',
    password: '',
    role: 'EMPLOYEE' as Role,
    manager_id: null as number | null,
    hire_date: '',
  }
  const [form, setForm] = useState(empty)
  const create = useAdminMutation(api.createUser)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    await create.mutateAsync(form)
    setForm(empty)
  }

  return (
    <form className="card form" onSubmit={(e) => void onSubmit(e).catch(() => {})}>
      <h3>Yeni kullanıcı</h3>
      <label>
        Ad soyad
        <input
          value={form.full_name}
          onChange={(e) => setForm({ ...form, full_name: e.target.value })}
          required
        />
      </label>
      <label>
        E-posta
        <input
          type="email"
          value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })}
          required
        />
      </label>
      <label>
        Geçici parola (en az 8 karakter)
        <input
          type="password"
          value={form.password}
          minLength={8}
          onChange={(e) => setForm({ ...form, password: e.target.value })}
          required
        />
      </label>
      <div className="row">
        <label>
          Rol
          <select
            value={form.role}
            onChange={(e) => setForm({ ...form, role: e.target.value as Role })}
          >
            {ROLES.map((r) => (
              <option key={r} value={r}>
                {ROLE_LABELS[r]}
              </option>
            ))}
          </select>
        </label>
        <label>
          İşe giriş
          <input
            type="date"
            value={form.hire_date}
            onChange={(e) => setForm({ ...form, hire_date: e.target.value })}
            required
          />
        </label>
      </div>
      <label>
        Yönetici
        <ManagerSelect
          users={users}
          value={form.manager_id}
          onChange={(manager_id) => setForm({ ...form, manager_id })}
        />
      </label>
      <ErrorText error={create.error} />
      {create.isSuccess && <p className="success">Kullanıcı oluşturuldu.</p>}
      <button type="submit" disabled={create.isPending}>
        Oluştur
      </button>
    </form>
  )
}

function UserRow({ user, users }: { user: UserAdmin; users: UserAdmin[] }) {
  const update = useAdminMutation((body: Parameters<typeof api.updateUser>[1]) =>
    api.updateUser(user.id, body),
  )
  return (
    <tr className={user.is_active ? undefined : 'inactive'}>
      <td>
        {user.full_name}
        <div className="muted">{user.email}</div>
      </td>
      <td>
        <select
          aria-label={`${user.full_name} rolü`}
          value={user.role}
          disabled={update.isPending}
          onChange={(e) => update.mutate({ role: e.target.value as Role })}
        >
          {ROLES.map((r) => (
            <option key={r} value={r}>
              {ROLE_LABELS[r]}
            </option>
          ))}
        </select>
      </td>
      <td>
        <ManagerSelect
          users={users}
          value={user.manager_id}
          excludeId={user.id}
          onChange={(manager_id) => update.mutate({ manager_id })}
        />
      </td>
      <td>
        <input
          type="date"
          aria-label={`${user.full_name} işe giriş tarihi`}
          value={user.hire_date}
          disabled={update.isPending}
          // Date inputs emit change only for a complete date; '' means the field was cleared.
          onChange={(e) => {
            if (e.target.value && e.target.value !== user.hire_date) {
              update.mutate({ hire_date: e.target.value })
            }
          }}
        />
      </td>
      <td>
        <button
          type="button"
          className="secondary"
          disabled={update.isPending}
          onClick={() => update.mutate({ is_active: !user.is_active })}
        >
          {user.is_active ? 'Pasifleştir' : 'Aktifleştir'}
        </button>
        <ErrorText error={update.error} />
      </td>
    </tr>
  )
}

export function UsersAdmin() {
  const users = useQuery({ queryKey: keys.users, queryFn: api.users })
  if (users.isPending) return <Loading />
  if (users.error) return <ErrorText error={users.error} />

  return (
    <div className="split">
      <section className="card grow">
        <h3>Kullanıcılar</h3>
        <table>
          <thead>
            <tr>
              <th>Kullanıcı</th>
              <th>Rol</th>
              <th>Yönetici</th>
              <th>İşe giriş</th>
              <th>Durum</th>
            </tr>
          </thead>
          <tbody>
            {users.data.map((u) => (
              <UserRow key={u.id} user={u} users={users.data} />
            ))}
          </tbody>
        </table>
      </section>
      <CreateUserForm users={users.data} />
    </div>
  )
}
