import React, { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  ArrowLeft, Send, Zap, Plus, Trash2, Users, Target,
  FileText, Mail, Globe, Building2, Pencil, X, BarChart3, TrendingUp,
} from 'lucide-react'
import { clientsAPI, reportsAPI } from '../services/api'
import toast from 'react-hot-toast'
import { format } from 'date-fns'
import { ptBR } from 'date-fns/locale'

const FREQ_LABELS = { monthly: 'Mensal', bimonthly: 'Bimestral', quarterly: 'Trimestral' }

function EditClientModal({ open, onClose, client, onSaved }) {
  const [form, setForm] = useState({
    company_name: '', market_scope: '', market_keywords: '',
    frequency: 'monthly', notes: '', is_active: true,
  })
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    if (client && open) {
      setForm({
        company_name: client.company_name || '',
        market_scope: client.market_scope || '',
        market_keywords: (client.market_keywords || []).join(', '),
        frequency: client.frequency || 'monthly',
        notes: client.notes || '',
        is_active: client.is_active,
      })
    }
  }, [client, open])

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      const payload = {
        ...form,
        market_keywords: form.market_keywords.split(',').map((k) => k.trim()).filter(Boolean),
      }
      await clientsAPI.update(client.id, payload)
      toast.success('Cliente atualizado com sucesso')
      onSaved()
      onClose()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Erro ao atualizar cliente')
    } finally {
      setSaving(false)
    }
  }

  if (!open) return null

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="bg-sc-black-card border border-white/[0.08] rounded-2xl w-full max-w-lg animate-fade-in">
        <div className="px-6 py-4 border-b border-white/[0.06] flex items-center justify-between">
          <h2 className="text-lg font-bold text-sc-white">Editar Cliente</h2>
          <button onClick={onClose} className="p-1 text-sc-gray hover:text-sc-white">
            <X className="w-4 h-4" />
          </button>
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
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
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
                Status
              </label>
              <select
                value={form.is_active ? 'true' : 'false'}
                onChange={(e) => setForm({ ...form, is_active: e.target.value === 'true' })}
                className="w-full bg-sc-gray-dark border border-white/[0.08] rounded-xl px-4 py-2.5 text-sm text-sc-white focus:outline-none focus:border-sc-red"
              >
                <option value="true">Ativo</option>
                <option value="false">Inativo</option>
              </select>
            </div>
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
              {saving ? 'Salvando...' : 'Salvar Alterações'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

export default function ClientDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [client, setClient] = useState(null)
  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [generatingSizing, setGeneratingSizing] = useState(false)
  const [generatingTrends, setGeneratingTrends] = useState(false)

  // Mini-forms
  const [newRecipient, setNewRecipient] = useState({ name: '', email: '' })
  const [newCompetitor, setNewCompetitor] = useState({ company_name: '', website: '', is_benchmark: false })
  const [showAddRecipient, setShowAddRecipient] = useState(false)
  const [showAddCompetitor, setShowAddCompetitor] = useState(false)
  const [showEditClient, setShowEditClient] = useState(false)

  const fetchData = async () => {
    try {
      const [cRes, rRes] = await Promise.all([
        clientsAPI.get(id),
        reportsAPI.list(id),
      ])
      setClient(cRes.data)
      setReports(rRes.data)
    } catch {
      toast.error('Erro ao carregar dados do cliente')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [id])

  const handleGenerate = async (sendNow) => {
    setGenerating(true)
    try {
      await reportsAPI.generate(id, sendNow)
      toast.success(sendNow
        ? 'Relatório sendo gerado e será enviado por e-mail'
        : 'Relatório sendo gerado...')
      setTimeout(fetchData, 3000)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Erro ao gerar relatório')
    } finally {
      setGenerating(false)
    }
  }

  const handleGenerateSizing = async (sendNow) => {
    setGeneratingSizing(true)
    try {
      await reportsAPI.generateSizing(id, sendNow)
      toast.success(sendNow
        ? 'Market Sizing sendo gerado e será enviado por e-mail'
        : 'Market Sizing sendo gerado...')
      setTimeout(fetchData, 5000)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Erro ao gerar Market Sizing')
    } finally {
      setGeneratingSizing(false)
    }
  }

  const handleGenerateTrends = async (sendNow) => {
    setGeneratingTrends(true)
    try {
      await reportsAPI.generateTrends(id, sendNow)
      toast.success(sendNow
        ? 'Tendências Digitais sendo gerado e será enviado por e-mail'
        : 'Tendências Digitais sendo gerado...')
      setTimeout(fetchData, 5000)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Erro ao gerar Tendências Digitais')
    } finally {
      setGeneratingTrends(false)
    }
  }

  const handleAddRecipient = async (e) => {
    e.preventDefault()
    try {
      await clientsAPI.addRecipient(id, newRecipient)
      toast.success('Destinatário adicionado')
      setNewRecipient({ name: '', email: '' })
      setShowAddRecipient(false)
      fetchData()
    } catch {
      toast.error('Erro ao adicionar destinatário')
    }
  }

  const handleRemoveRecipient = async (recipientId) => {
    if (!confirm('Remover este destinatário?')) return
    try {
      await clientsAPI.removeRecipient(id, recipientId)
      toast.success('Destinatário removido')
      fetchData()
    } catch {
      toast.error('Erro ao remover')
    }
  }

  const handleAddCompetitor = async (e) => {
    e.preventDefault()
    try {
      await clientsAPI.addCompetitor(id, newCompetitor)
      toast.success('Concorrente adicionado')
      setNewCompetitor({ company_name: '', website: '', is_benchmark: false })
      setShowAddCompetitor(false)
      fetchData()
    } catch {
      toast.error('Erro ao adicionar concorrente')
    }
  }

  const handleRemoveCompetitor = async (competitorId) => {
    if (!confirm('Remover este concorrente?')) return
    try {
      await clientsAPI.removeCompetitor(id, competitorId)
      toast.success('Concorrente removido')
      fetchData()
    } catch {
      toast.error('Erro ao remover')
    }
  }

  if (loading) {
    return (
      <div className="flex justify-center py-20">
        <div className="animate-pulse-red w-3 h-3 bg-sc-red rounded-full" />
      </div>
    )
  }

  if (!client) return <div className="text-sc-gray text-center mt-20">Cliente não encontrado</div>

  return (
    <div className="space-y-6 max-w-5xl">
      {/* Header */}
      <div className="flex items-center gap-4">
        <button onClick={() => navigate('/clients')} className="p-2 rounded-xl hover:bg-white/[0.04] text-sc-gray hover:text-sc-white transition-colors">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <div className="flex-1">
          <h1 className="text-2xl font-bold">{client.company_name}</h1>
          <p className="text-sc-gray text-sm">{client.market_scope}</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setShowEditClient(true)}
            className="flex items-center gap-2 bg-sc-gray-dark border border-white/[0.08] text-sc-gray px-4 py-2.5 rounded-xl text-sm hover:text-sc-white hover:bg-white/[0.08] transition-colors"
          >
            <Pencil className="w-4 h-4" /> Editar
          </button>
          <button
            onClick={() => handleGenerateTrends(false)}
            disabled={generatingTrends}
            className="flex items-center gap-2 bg-sc-gray-dark border border-blue-400/30 text-blue-400 px-4 py-2.5 rounded-xl text-sm hover:bg-blue-400/10 transition-colors disabled:opacity-50"
          >
            <TrendingUp className="w-4 h-4" /> {generatingTrends ? 'Gerando...' : 'Tendências Digitais'}
          </button>
          <button
            onClick={() => handleGenerateSizing(false)}
            disabled={generatingSizing}
            className="flex items-center gap-2 bg-sc-gray-dark border border-sc-teal/30 text-sc-teal px-4 py-2.5 rounded-xl text-sm hover:bg-sc-teal/10 transition-colors disabled:opacity-50"
          >
            <BarChart3 className="w-4 h-4" /> {generatingSizing ? 'Gerando...' : 'Market Sizing'}
          </button>
          <button
            onClick={() => handleGenerate(false)}
            disabled={generating}
            className="flex items-center gap-2 bg-sc-gray-dark border border-white/[0.08] text-sc-white px-4 py-2.5 rounded-xl text-sm hover:bg-white/[0.08] transition-colors disabled:opacity-50"
          >
            <Zap className="w-4 h-4" /> {generating ? 'Gerando...' : 'Gerar Relatório'}
          </button>
          <button
            onClick={() => handleGenerate(true)}
            disabled={generating}
            className="flex items-center gap-2 bg-sc-red hover:bg-sc-red-hover text-white px-4 py-2.5 rounded-xl text-sm font-semibold transition-colors disabled:opacity-50"
          >
            <Send className="w-4 h-4" /> Gerar e Enviar
          </button>
        </div>
      </div>

      {/* Info Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-sc-black-card border border-white/[0.06] rounded-xl p-4">
          <div className="text-[10px] text-sc-gray uppercase tracking-wider mb-1">Frequência</div>
          <div className="text-sm font-semibold">{FREQ_LABELS[client.frequency]}</div>
        </div>
        <div className="bg-sc-black-card border border-white/[0.06] rounded-xl p-4">
          <div className="text-[10px] text-sc-gray uppercase tracking-wider mb-1">Próximo Relatório</div>
          <div className="text-sm font-semibold">
            {client.next_report_date
              ? format(new Date(client.next_report_date), "dd MMM yyyy", { locale: ptBR })
              : '—'}
          </div>
        </div>
        <div className="bg-sc-black-card border border-white/[0.06] rounded-xl p-4">
          <div className="text-[10px] text-sc-gray uppercase tracking-wider mb-1">Relatórios</div>
          <div className="text-sm font-semibold">{client.total_reports}</div>
        </div>
        <div className="bg-sc-black-card border border-white/[0.06] rounded-xl p-4">
          <div className="text-[10px] text-sc-gray uppercase tracking-wider mb-1">Custo Total</div>
          <div className="text-sm font-semibold text-sc-teal">${client.total_cost_usd.toFixed(2)}</div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recipients */}
        <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl overflow-hidden">
          <div className="px-5 py-4 border-b border-white/[0.06] flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Mail className="w-4 h-4 text-sc-red" />
              <h2 className="text-sm font-semibold">Destinatários</h2>
            </div>
            <button onClick={() => setShowAddRecipient(true)} className="p-1.5 rounded-lg hover:bg-white/[0.06] text-sc-gray hover:text-sc-white transition-colors">
              <Plus className="w-4 h-4" />
            </button>
          </div>
          <div className="divide-y divide-white/[0.04]">
            {client.recipients.length === 0 && (
              <div className="px-5 py-8 text-center text-sc-gray text-xs">Nenhum destinatário</div>
            )}
            {client.recipients.map((r) => (
              <div key={r.id} className="px-5 py-3 flex items-center justify-between group">
                <div>
                  <div className="text-sm text-sc-white">{r.name}</div>
                  <div className="text-xs text-sc-gray">{r.email}</div>
                </div>
                <button onClick={() => handleRemoveRecipient(r.id)} className="opacity-0 group-hover:opacity-100 p-1.5 rounded-lg hover:bg-red-500/10 text-sc-gray hover:text-red-400 transition-all">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
            {showAddRecipient && (
              <form onSubmit={handleAddRecipient} className="px-5 py-3 space-y-2 bg-white/[0.02]">
                <input type="text" required placeholder="Nome" value={newRecipient.name}
                  onChange={(e) => setNewRecipient({ ...newRecipient, name: e.target.value })}
                  className="w-full bg-sc-gray-dark border border-white/[0.08] rounded-lg px-3 py-2 text-xs text-sc-white focus:outline-none focus:border-sc-red" />
                <input type="email" required placeholder="E-mail" value={newRecipient.email}
                  onChange={(e) => setNewRecipient({ ...newRecipient, email: e.target.value })}
                  className="w-full bg-sc-gray-dark border border-white/[0.08] rounded-lg px-3 py-2 text-xs text-sc-white focus:outline-none focus:border-sc-red" />
                <div className="flex gap-2">
                  <button type="button" onClick={() => setShowAddRecipient(false)} className="flex-1 py-1.5 rounded-lg border border-white/[0.08] text-sc-gray text-xs">Cancelar</button>
                  <button type="submit" className="flex-1 py-1.5 rounded-lg bg-sc-red text-white text-xs font-semibold">Adicionar</button>
                </div>
              </form>
            )}
          </div>
        </div>

        {/* Competitors */}
        <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl overflow-hidden">
          <div className="px-5 py-4 border-b border-white/[0.06] flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Target className="w-4 h-4 text-sc-red" />
              <h2 className="text-sm font-semibold">Concorrentes e Benchmarks</h2>
            </div>
            <button onClick={() => setShowAddCompetitor(true)} className="p-1.5 rounded-lg hover:bg-white/[0.06] text-sc-gray hover:text-sc-white transition-colors">
              <Plus className="w-4 h-4" />
            </button>
          </div>
          <div className="divide-y divide-white/[0.04]">
            {client.competitors.length === 0 && (
              <div className="px-5 py-8 text-center text-sc-gray text-xs">Nenhum concorrente cadastrado</div>
            )}
            {client.competitors.map((c) => (
              <div key={c.id} className="px-5 py-3 flex items-center justify-between group">
                <div className="flex items-center gap-2">
                  <div className={`w-2 h-2 rounded-full ${c.is_benchmark ? 'bg-sc-teal' : 'bg-sc-red'}`} />
                  <div>
                    <div className="text-sm text-sc-white">{c.company_name}</div>
                    <div className="text-[10px] text-sc-gray">
                      {c.is_benchmark ? 'Benchmark' : 'Concorrente'}
                      {c.website && <> · <a href={c.website} target="_blank" rel="noopener" className="text-sc-teal hover:underline">{c.website}</a></>}
                    </div>
                  </div>
                </div>
                <button onClick={() => handleRemoveCompetitor(c.id)} className="opacity-0 group-hover:opacity-100 p-1.5 rounded-lg hover:bg-red-500/10 text-sc-gray hover:text-red-400 transition-all">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
            {showAddCompetitor && (
              <form onSubmit={handleAddCompetitor} className="px-5 py-3 space-y-2 bg-white/[0.02]">
                <input type="text" required placeholder="Nome da empresa" value={newCompetitor.company_name}
                  onChange={(e) => setNewCompetitor({ ...newCompetitor, company_name: e.target.value })}
                  className="w-full bg-sc-gray-dark border border-white/[0.08] rounded-lg px-3 py-2 text-xs text-sc-white focus:outline-none focus:border-sc-red" />
                <input type="url" placeholder="Website (opcional)" value={newCompetitor.website}
                  onChange={(e) => setNewCompetitor({ ...newCompetitor, website: e.target.value })}
                  className="w-full bg-sc-gray-dark border border-white/[0.08] rounded-lg px-3 py-2 text-xs text-sc-white focus:outline-none focus:border-sc-red" />
                <label className="flex items-center gap-2 text-xs text-sc-gray cursor-pointer">
                  <input type="checkbox" checked={newCompetitor.is_benchmark}
                    onChange={(e) => setNewCompetitor({ ...newCompetitor, is_benchmark: e.target.checked })}
                    className="accent-sc-teal" />
                  É benchmark (não concorrente direto)
                </label>
                <div className="flex gap-2">
                  <button type="button" onClick={() => setShowAddCompetitor(false)} className="flex-1 py-1.5 rounded-lg border border-white/[0.08] text-sc-gray text-xs">Cancelar</button>
                  <button type="submit" className="flex-1 py-1.5 rounded-lg bg-sc-red text-white text-xs font-semibold">Adicionar</button>
                </div>
              </form>
            )}
          </div>
        </div>
      </div>

      {/* Reports History */}
      <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl overflow-hidden">
        <div className="px-5 py-4 border-b border-white/[0.06] flex items-center gap-2">
          <FileText className="w-4 h-4 text-sc-red" />
          <h2 className="text-sm font-semibold">Histórico de Relatórios</h2>
        </div>
        {reports.length === 0 ? (
          <div className="px-5 py-12 text-center text-sc-gray text-sm">
            Nenhum relatório gerado ainda
          </div>
        ) : (
          <div className="divide-y divide-white/[0.04]">
            {reports.map((r) => {
              const statusColors = {
                pending: 'bg-yellow-500/10 text-yellow-400',
                generating: 'bg-blue-500/10 text-blue-400',
                completed: 'bg-green-500/10 text-green-400',
                sent: 'bg-sc-teal/10 text-sc-teal',
                failed: 'bg-red-500/10 text-red-400',
              }
              const statusLabels = {
                pending: 'Pendente',
                generating: 'Gerando...',
                completed: 'Pronto',
                sent: 'Enviado',
                failed: 'Falhou',
              }
              return (
                <div
                  key={r.id}
                  onClick={() => navigate(`/reports/${r.id}`)}
                  className="px-5 py-3 flex items-center justify-between cursor-pointer hover:bg-white/[0.02] transition-colors"
                >
                  <div className="flex items-center gap-2.5">
                    {r.report_type === 'sizing' ? (
                      <BarChart3 className="w-4 h-4 text-sc-teal shrink-0" />
                    ) : r.report_type === 'trends' ? (
                      <TrendingUp className="w-4 h-4 text-blue-400 shrink-0" />
                    ) : (
                      <FileText className="w-4 h-4 text-sc-red shrink-0" />
                    )}
                    <div>
                      <div className="text-sm text-sc-white flex items-center gap-2">
                        {r.title}
                        {r.report_type === 'sizing' && (
                          <span className="text-[9px] uppercase tracking-wider font-medium px-1.5 py-0.5 rounded bg-sc-teal/10 text-sc-teal">
                            TAM/SAM/SOM
                          </span>
                        )}
                        {r.report_type === 'trends' && (
                          <span className="text-[9px] uppercase tracking-wider font-medium px-1.5 py-0.5 rounded bg-blue-400/10 text-blue-400">
                            DIGITAL
                          </span>
                        )}
                      </div>
                      <div className="text-xs text-sc-gray">
                        {format(new Date(r.created_at), "dd MMM yyyy 'às' HH:mm", { locale: ptBR })}
                        {r.ai_provider_used && <> · via {r.ai_provider_used}</>}
                      </div>
                    </div>
                  </div>
                  <span className={`text-[10px] uppercase tracking-wider font-medium px-2.5 py-1 rounded-full ${statusColors[r.status] || ''}`}>
                    {statusLabels[r.status] || r.status}
                  </span>
                </div>
              )
            })}
          </div>
        )}
      </div>

      <EditClientModal
        open={showEditClient}
        onClose={() => setShowEditClient(false)}
        client={client}
        onSaved={fetchData}
      />
    </div>
  )
}
