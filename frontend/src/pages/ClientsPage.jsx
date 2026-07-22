import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Plus, Building2, Users, FileText, Search,
  ToggleLeft, ToggleRight,
} from 'lucide-react'
import { clientsAPI } from '../services/api'
import toast from 'react-hot-toast'

const FREQ_LABELS = { monthly: 'Mensal', bimonthly: 'Bimestral', quarterly: 'Trimestral' }

function NewClientModal({ open, onClose, onCreated }) {
  const [form, setForm] = useState({
    company_name: '', market_scope: '', market_keywords: '',
    frequency: 'monthly', notes: '',
  })
  const [saving, setSaving] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      const payload = {
        ...form,
        market_keywords: form.market_keywords.split(',').map((k) => k.trim()).filter(Boolean),
      }
      await clientsAPI.create(payload)
      toast.success('Cliente criado com sucesso')
      onCreated()
      onClose()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Erro ao criar cliente')
    } finally {
      setSaving(false)
    }
  }

  if (!open) return null

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="bg-sc-black-card border border-white/[0.08] rounded-2xl w-full max-w-lg animate-fade-in">
        <div className="px-6 py-4 border-b border-white/[0.06]">
          <h2 className="text-lg font-bold text-sc-white">Novo Cliente Elite</h2>
        </div>
        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div>
            <label className="block text-xs font-medium text-sc-gray uppercase tracking-wider mb-1.5">
              Empresa
            </label>
            <input
              type="text" required value={form.company_name}
              onChange={(e) => setForm({ ...form, company_name: e.target.value })}
              className="w-full bg-sc-gray-dark border border-white/[0.08] rounded-xl px-4 py-2.5 text-sm text-sc-white focus:outline-none focus:border-sc-red"
              placeholder="Nome da empresa"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-sc-gray uppercase tracking-wider mb-1.5">
              Mercado / Escopo
            </label>
            <textarea
              required value={form.market_scope}
              onChange={(e) => setForm({ ...form, market_scope: e.target.value })}
              className="w-full bg-sc-gray-dark border border-white/[0.08] rounded-xl px-4 py-2.5 text-sm text-sc-white focus:outline-none focus:border-sc-red h-20 resize-none"
              placeholder="Ex: Varejo de moda esportiva premium no Brasil"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-sc-gray uppercase tracking-wider mb-1.5">
              Keywords (separadas por vírgula)
            </label>
            <input
              type="text" value={form.market_keywords}
              onChange={(e) => setForm({ ...form, market_keywords: e.target.value })}
              className="w-full bg-sc-gray-dark border border-white/[0.08] rounded-xl px-4 py-2.5 text-sm text-sc-white focus:outline-none focus:border-sc-red"
              placeholder="varejo, moda, esporte, premium"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-sc-gray uppercase tracking-wider mb-1.5">
              Frequência
            </label>
            <select
              value={form.frequency}
              onChange={(e) => setForm({ ...form, frequency: e.target.value })}
              className="w-full bg-sc-gray-dark border border-white/[0.08] rounded-xl px-4 py-2.5 text-sm text-sc-white focus:outline-none focus:border-sc-red"
            >
              <option value="monthly">Mensal</option>
              <option value="bimonthly">Bimestral</option>
              <option value="quarterly">Trimestral</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-sc-gray uppercase tracking-wider mb-1.5">
              Observações
            </label>
            <textarea
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              className="w-full bg-sc-gray-dark border border-white/[0.08] rounded-xl px-4 py-2.5 text-sm text-sc-white focus:outline-none focus:border-sc-red h-16 resize-none"
              placeholder="Notas internas sobre o cliente..."
            />
          </div>
          <div className="flex gap-3 pt-2">
            <button type="button" onClick={onClose}
              className="flex-1 py-2.5 rounded-xl border border-white/[0.08] text-sc-gray text-sm hover:bg-white/[0.04] transition-colors">
              Cancelar
            </button>
            <button type="submit" disabled={saving}
              className="flex-1 py-2.5 rounded-xl bg-sc-red text-white text-sm font-semibold uppercase tracking-wider hover:bg-sc-red-hover transition-colors disabled:opacity-50">
              {saving ? 'Criando...' : 'Criar Cliente'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

export default function ClientsPage() {
  const [clients, setClients] = useState([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [showModal, setShowModal] = useState(false)
  const navigate = useNavigate()

  const fetchClients = () => {
    clientsAPI.list()
      .then((res) => setClients(res.data))
      .catch(() => toast.error('Erro ao carregar clientes'))
      .finally(() => setLoading(false))
  }

  useEffect(() => { fetchClients() }, [])

  const filtered = clients.filter((c) =>
    c.company_name.toLowerCase().includes(search.toLowerCase()) ||
    c.market_scope.toLowerCase().includes(search.toLowerCase())
  )

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-wide">Clientes Elite</h1>
          <p className="text-sc-gray text-sm mt-1">Gestão dos clientes e seus relatórios de inteligência</p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="flex items-center gap-2 bg-sc-red hover:bg-sc-red-hover text-white px-5 py-2.5 rounded-xl text-sm font-semibold uppercase tracking-wider transition-colors"
        >
          <Plus className="w-4 h-4" /> Novo Cliente
        </button>
      </div>

      {/* Search */}
      <div className="relative max-w-md">
        <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-sc-gray" />
        <input
          type="text" value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="w-full bg-sc-black-card border border-white/[0.08] rounded-xl pl-10 pr-4 py-2.5 text-sm text-sc-white focus:outline-none focus:border-sc-red"
          placeholder="Buscar cliente ou mercado..."
        />
      </div>

      {/* Client Cards */}
      {loading ? (
        <div className="flex justify-center py-20">
          <div className="animate-pulse-red w-3 h-3 bg-sc-red rounded-full" />
        </div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-20 text-sc-gray">
          {search ? 'Nenhum cliente encontrado' : 'Nenhum cliente cadastrado ainda'}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {filtered.map((client) => (
            <div
              key={client.id}
              onClick={() => navigate(`/clients/${client.id}`)}
              className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-5 cursor-pointer hover:border-sc-red/30 transition-all group animate-fade-in"
            >
              <div className="flex items-start justify-between mb-3">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-sc-red/10 rounded-xl flex items-center justify-center group-hover:bg-sc-red/20 transition-colors">
                    <Building2 className="w-5 h-5 text-sc-red" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-sc-white text-sm">{client.company_name}</h3>
                    <span className={`text-[10px] uppercase tracking-wider font-medium px-2 py-0.5 rounded-full ${
                      client.is_active ? 'bg-green-500/10 text-green-400' : 'bg-red-500/10 text-red-400'
                    }`}>
                      {client.is_active ? 'Ativo' : 'Inativo'}
                    </span>
                  </div>
                </div>
                <span className="text-[10px] text-sc-gray uppercase tracking-wider bg-white/[0.04] px-2 py-1 rounded-lg">
                  {FREQ_LABELS[client.frequency] || client.frequency}
                </span>
              </div>
              <p className="text-xs text-sc-gray line-clamp-2 mb-4">{client.market_scope}</p>
              <div className="flex items-center gap-4 text-[11px] text-sc-gray">
                <span className="flex items-center gap-1">
                  <Users className="w-3 h-3" /> {client.recipient_count} dest.
                </span>
                <span className="flex items-center gap-1">
                  <FileText className="w-3 h-3" /> {client.report_count} relat.
                </span>
                <span className="ml-auto font-medium text-sc-teal">
                  ${client.total_cost_usd.toFixed(2)}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}

      <NewClientModal
        open={showModal}
        onClose={() => setShowModal(false)}
        onCreated={fetchClients}
      />
    </div>
  )
}
