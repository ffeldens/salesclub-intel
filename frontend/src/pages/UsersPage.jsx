import React, { useState, useEffect } from 'react'
import {
  Plus, Users, Trash2, Shield, ShieldOff, Pencil, X, Check,
} from 'lucide-react'
import { usersAPI } from '../services/api'
import toast from 'react-hot-toast'
import { format } from 'date-fns'
import { ptBR } from 'date-fns/locale'

function NewUserModal({ open, onClose, onCreated }) {
  const [form, setForm] = useState({ full_name: '', email: '', password: '' })
  const [saving, setSaving] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      await usersAPI.create(form)
      toast.success('Usuário criado com sucesso')
      setForm({ full_name: '', email: '', password: '' })
      onCreated()
      onClose()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Erro ao criar usuário')
    } finally {
      setSaving(false)
    }
  }

  if (!open) return null

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="bg-sc-black-card border border-white/[0.08] rounded-2xl w-full max-w-md animate-fade-in">
        <div className="px-6 py-4 border-b border-white/[0.06] flex items-center justify-between">
          <h2 className="text-lg font-bold text-sc-white">Novo Usuário</h2>
          <button onClick={onClose} className="p-1 text-sc-gray hover:text-sc-white">
            <X className="w-4 h-4" />
          </button>
        </div>
        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div>
            <label className="block text-xs font-medium text-sc-gray uppercase tracking-wider mb-1.5">
              Nome Completo
            </label>
            <input
              type="text" required value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              className="w-full bg-sc-gray-dark border border-white/[0.08] rounded-xl px-4 py-2.5 text-sm text-sc-white focus:outline-none focus:border-sc-red"
              placeholder="Nome do usuário"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-sc-gray uppercase tracking-wider mb-1.5">
              E-mail
            </label>
            <input
              type="email" required value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              className="w-full bg-sc-gray-dark border border-white/[0.08] rounded-xl px-4 py-2.5 text-sm text-sc-white focus:outline-none focus:border-sc-red"
              placeholder="email@empresa.com"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-sc-gray uppercase tracking-wider mb-1.5">
              Senha
            </label>
            <input
              type="password" required value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              className="w-full bg-sc-gray-dark border border-white/[0.08] rounded-xl px-4 py-2.5 text-sm text-sc-white focus:outline-none focus:border-sc-red"
              placeholder="Senha de acesso"
              minLength={6}
            />
          </div>
          <div className="flex gap-3 pt-2">
            <button type="button" onClick={onClose}
              className="flex-1 py-2.5 rounded-xl border border-white/[0.08] text-sc-gray text-sm hover:bg-white/[0.04] transition-colors">
              Cancelar
            </button>
            <button type="submit" disabled={saving}
              className="flex-1 py-2.5 rounded-xl bg-sc-red text-white text-sm font-semibold uppercase tracking-wider hover:bg-sc-red-hover transition-colors disabled:opacity-50">
              {saving ? 'Criando...' : 'Criar Usuário'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

export default function UsersPage() {
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [showModal, setShowModal] = useState(false)

  const fetchUsers = () => {
    usersAPI.list()
      .then((res) => setUsers(res.data))
      .catch(() => toast.error('Erro ao carregar usuários'))
      .finally(() => setLoading(false))
  }

  useEffect(() => { fetchUsers() }, [])

  const handleToggleActive = async (user) => {
    try {
      await usersAPI.update(user.id, { is_active: !user.is_active })
      toast.success(user.is_active ? 'Usuário desativado' : 'Usuário ativado')
      fetchUsers()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Erro ao atualizar')
    }
  }

  const handleDelete = async (user) => {
    if (!confirm(`Excluir o usuário "${user.full_name}"? Esta ação não pode ser desfeita.`)) return
    try {
      await usersAPI.delete(user.id)
      toast.success('Usuário excluído')
      fetchUsers()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Erro ao excluir')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-wide">Usuários</h1>
          <p className="text-sc-gray text-sm mt-1">Gerenciar administradores da plataforma</p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="flex items-center gap-2 bg-sc-red hover:bg-sc-red-hover text-white px-5 py-2.5 rounded-xl text-sm font-semibold uppercase tracking-wider transition-colors"
        >
          <Plus className="w-4 h-4" /> Novo Usuário
        </button>
      </div>

      {loading ? (
        <div className="flex justify-center py-20">
          <div className="animate-pulse-red w-3 h-3 bg-sc-red rounded-full" />
        </div>
      ) : (
        <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl overflow-hidden">
          <div className="divide-y divide-white/[0.04]">
            {users.map((user) => (
              <div key={user.id} className="px-5 py-4 flex items-center justify-between group">
                <div className="flex items-center gap-4">
                  <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${
                    user.is_superadmin ? 'bg-sc-red/10' : 'bg-white/[0.04]'
                  }`}>
                    {user.is_superadmin
                      ? <Shield className="w-5 h-5 text-sc-red" />
                      : <Users className="w-5 h-5 text-sc-gray" />}
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium text-sc-white">{user.full_name}</span>
                      {user.is_superadmin && (
                        <span className="text-[9px] uppercase tracking-wider font-bold bg-sc-red/10 text-sc-red px-2 py-0.5 rounded-full">
                          Super Admin
                        </span>
                      )}
                      <span className={`text-[9px] uppercase tracking-wider font-medium px-2 py-0.5 rounded-full ${
                        user.is_active ? 'bg-green-500/10 text-green-400' : 'bg-red-500/10 text-red-400'
                      }`}>
                        {user.is_active ? 'Ativo' : 'Inativo'}
                      </span>
                    </div>
                    <div className="text-xs text-sc-gray mt-0.5">{user.email}</div>
                    <div className="text-[10px] text-sc-gray/60 mt-0.5">
                      Criado em {format(new Date(user.created_at), "dd MMM yyyy", { locale: ptBR })}
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                  <button
                    onClick={() => handleToggleActive(user)}
                    className={`p-2 rounded-lg transition-colors ${
                      user.is_active
                        ? 'hover:bg-yellow-500/10 text-sc-gray hover:text-yellow-400'
                        : 'hover:bg-green-500/10 text-sc-gray hover:text-green-400'
                    }`}
                    title={user.is_active ? 'Desativar' : 'Ativar'}
                  >
                    {user.is_active ? <ShieldOff className="w-4 h-4" /> : <Check className="w-4 h-4" />}
                  </button>
                  {!user.is_superadmin && (
                    <button
                      onClick={() => handleDelete(user)}
                      className="p-2 rounded-lg hover:bg-red-500/10 text-sc-gray hover:text-red-400 transition-colors"
                      title="Excluir"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <NewUserModal
        open={showModal}
        onClose={() => setShowModal(false)}
        onCreated={fetchUsers}
      />
    </div>
  )
}
