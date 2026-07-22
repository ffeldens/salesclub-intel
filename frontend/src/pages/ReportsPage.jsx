import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { FileText, Search, Download, Send, BarChart3, TrendingUp } from 'lucide-react'
import { reportsAPI } from '../services/api'
import toast from 'react-hot-toast'
import { format } from 'date-fns'
import { ptBR } from 'date-fns/locale'

const STATUS_CONFIG = {
  pending:    { label: 'Pendente',   css: 'bg-yellow-500/10 text-yellow-400' },
  generating: { label: 'Gerando...', css: 'bg-blue-500/10 text-blue-400' },
  completed:  { label: 'Pronto',     css: 'bg-green-500/10 text-green-400' },
  sent:       { label: 'Enviado',    css: 'bg-sc-teal/10 text-sc-teal' },
  failed:     { label: 'Falhou',     css: 'bg-red-500/10 text-red-400' },
}

export default function ReportsPage() {
  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const navigate = useNavigate()

  useEffect(() => {
    reportsAPI.list(null, 100)
      .then((res) => setReports(res.data))
      .catch(() => toast.error('Erro ao carregar relatórios'))
      .finally(() => setLoading(false))
  }, [])

  const filtered = reports.filter((r) =>
    r.title.toLowerCase().includes(search.toLowerCase()) ||
    r.company_name.toLowerCase().includes(search.toLowerCase())
  )

  const handleSend = async (e, reportId) => {
    e.stopPropagation()
    try {
      await reportsAPI.send(reportId)
      toast.success('Relatório sendo reenviado por e-mail')
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Erro ao enviar')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-wide">Relatórios</h1>
        <p className="text-sc-gray text-sm mt-1">Todos os relatórios de inteligência gerados</p>
      </div>

      <div className="relative max-w-md">
        <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-sc-gray" />
        <input
          type="text" value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="w-full bg-sc-black-card border border-white/[0.08] rounded-xl pl-10 pr-4 py-2.5 text-sm text-sc-white focus:outline-none focus:border-sc-red"
          placeholder="Buscar por título ou empresa..."
        />
      </div>

      {loading ? (
        <div className="flex justify-center py-20">
          <div className="animate-pulse-red w-3 h-3 bg-sc-red rounded-full" />
        </div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-20 text-sc-gray">Nenhum relatório encontrado</div>
      ) : (
        <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-[10px] text-sc-gray uppercase tracking-wider border-b border-white/[0.06]">
                <th className="text-left px-5 py-3">Relatório</th>
                <th className="text-left px-5 py-3">Empresa</th>
                <th className="text-left px-5 py-3">Período</th>
                <th className="text-center px-5 py-3">Status</th>
                <th className="text-left px-5 py-3">Provedor</th>
                <th className="text-right px-5 py-3">Ações</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((r) => {
                const cfg = STATUS_CONFIG[r.status] || STATUS_CONFIG.pending
                return (
                  <tr
                    key={r.id}
                    onClick={() => navigate(`/reports/${r.id}`)}
                    className="border-b border-white/[0.04] cursor-pointer hover:bg-white/[0.02] transition-colors"
                  >
                    <td className="px-5 py-3">
                      <div className="font-medium text-sc-white flex items-center gap-2">
                        {r.report_type === 'sizing' ? (
                          <BarChart3 className="w-3.5 h-3.5 text-sc-teal shrink-0" />
                        ) : r.report_type === 'trends' ? (
                          <TrendingUp className="w-3.5 h-3.5 text-blue-400 shrink-0" />
                        ) : (
                          <FileText className="w-3.5 h-3.5 text-sc-red shrink-0" />
                        )}
                        {r.title}
                        {r.report_type === 'sizing' && (
                          <span className="text-[8px] uppercase tracking-wider font-medium px-1.5 py-0.5 rounded bg-sc-teal/10 text-sc-teal">
                            TAM/SAM/SOM
                          </span>
                        )}
                        {r.report_type === 'trends' && (
                          <span className="text-[8px] uppercase tracking-wider font-medium px-1.5 py-0.5 rounded bg-blue-400/10 text-blue-400">
                            DIGITAL
                          </span>
                        )}
                      </div>
                      <div className="text-[10px] text-sc-gray pl-5">
                        {format(new Date(r.created_at), "dd MMM yyyy HH:mm", { locale: ptBR })}
                      </div>
                    </td>
                    <td className="px-5 py-3 text-sc-gray">{r.company_name}</td>
                    <td className="px-5 py-3 text-sc-gray text-xs">
                      {format(new Date(r.analysis_period_start), "dd/MM/yy")} — {format(new Date(r.analysis_period_end), "dd/MM/yy")}
                    </td>
                    <td className="px-5 py-3 text-center">
                      <span className={`text-[10px] uppercase tracking-wider font-medium px-2.5 py-1 rounded-full ${cfg.css}`}>
                        {cfg.label}
                      </span>
                    </td>
                    <td className="px-5 py-3 text-xs text-sc-gray">{r.ai_provider_used || '—'}</td>
                    <td className="px-5 py-3 text-right">
                      <div className="flex items-center justify-end gap-1">
                        {(r.status === 'completed' || r.status === 'sent') && (
                          <>
                            <a
                              href={reportsAPI.downloadUrl(r.id)}
                              onClick={(e) => e.stopPropagation()}
                              target="_blank"
                              className="p-1.5 rounded-lg hover:bg-white/[0.06] text-sc-gray hover:text-sc-white transition-colors"
                              title="Download PDF"
                            >
                              <Download className="w-3.5 h-3.5" />
                            </a>
                            <button
                              onClick={(e) => handleSend(e, r.id)}
                              className="p-1.5 rounded-lg hover:bg-sc-red/10 text-sc-gray hover:text-sc-red transition-colors"
                              title="Reenviar por e-mail"
                            >
                              <Send className="w-3.5 h-3.5" />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
