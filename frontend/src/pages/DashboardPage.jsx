import React, { useState, useEffect } from 'react'
import {
  Building2, FileText, DollarSign, TrendingUp,
  Calendar, Activity,
} from 'lucide-react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, PieChart, Pie, Cell, Legend,
} from 'recharts'
import { dashboardAPI } from '../services/api'

const COLORS = ['#AF0002', '#BF2C2D', '#6AD1D2', '#FA0100', '#54595F', '#FF9800']

function StatCard({ icon: Icon, label, value, sub, accent = false }) {
  return (
    <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-5 animate-fade-in">
      <div className="flex items-start justify-between mb-3">
        <div className={`p-2.5 rounded-xl ${accent ? 'bg-sc-red/10' : 'bg-white/[0.04]'}`}>
          <Icon className={`w-5 h-5 ${accent ? 'text-sc-red' : 'text-sc-gray'}`} />
        </div>
      </div>
      <div className="text-2xl font-bold text-sc-white">{value}</div>
      <div className="text-xs text-sc-gray mt-1">{label}</div>
      {sub && <div className="text-[10px] text-sc-teal mt-1">{sub}</div>}
    </div>
  )
}

export default function DashboardPage() {
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    dashboardAPI.stats()
      .then((res) => setStats(res.data))
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-pulse-red w-3 h-3 bg-sc-red rounded-full" />
      </div>
    )
  }

  if (!stats) {
    return <div className="text-sc-gray text-center mt-20">Erro ao carregar dados</div>
  }

  const costChartData = stats.client_costs.map((c) => ({
    name: c.company_name.length > 15 ? c.company_name.slice(0, 15) + '…' : c.company_name,
    custo: Number(c.total_cost_usd.toFixed(2)),
    projecao: Number(c.projected_annual_cost.toFixed(2)),
  }))

  const pieData = stats.client_costs
    .filter((c) => c.total_cost_usd > 0)
    .map((c) => ({ name: c.company_name, value: Number(c.total_cost_usd.toFixed(2)) }))

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-wide">Dashboard</h1>
        <p className="text-sc-gray text-sm mt-1">Visão geral da inteligência de mercado</p>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        <StatCard icon={Building2} label="Clientes Ativos" value={stats.active_clients} sub={`${stats.total_clients} total`} accent />
        <StatCard icon={FileText} label="Relatórios Gerados" value={stats.total_reports} />
        <StatCard icon={Calendar} label="Este Mês" value={stats.reports_this_month} />
        <StatCard icon={DollarSign} label="Custo Total (USD)" value={`$${stats.total_cost_usd.toFixed(2)}`} />
        <StatCard icon={Activity} label="Média Mensal" value={`$${stats.monthly_avg_cost.toFixed(2)}`} />
        <StatCard icon={TrendingUp} label="Projeção Anual" value={`$${stats.projected_annual_cost.toFixed(0)}`} accent />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Bar Chart — Cost per Client */}
        <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
          <h2 className="text-sm font-semibold text-sc-white mb-4">Custo por Cliente (USD)</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={costChartData} margin={{ top: 5, right: 20, left: 10, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                <XAxis dataKey="name" tick={{ fill: '#54595F', fontSize: 10 }} />
                <YAxis tick={{ fill: '#54595F', fontSize: 10 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1F2124',
                    border: '1px solid rgba(255,255,255,0.1)',
                    borderRadius: 12,
                    color: '#FAFAFA',
                    fontSize: 12,
                  }}
                />
                <Bar dataKey="custo" name="Custo Real" fill="#AF0002" radius={[6, 6, 0, 0]} />
                <Bar dataKey="projecao" name="Projeção Anual" fill="#6AD1D2" radius={[6, 6, 0, 0]} opacity={0.5} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Pie Chart — Cost Distribution */}
        <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
          <h2 className="text-sm font-semibold text-sc-white mb-4">Distribuição de Custos</h2>
          <div className="h-72">
            {pieData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={3}
                    dataKey="value"
                    label={({ name, percent }) => `${name} (${(percent * 100).toFixed(0)}%)`}
                  >
                    {pieData.map((_, i) => (
                      <Cell key={i} fill={COLORS[i % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#1F2124',
                      border: '1px solid rgba(255,255,255,0.1)',
                      borderRadius: 12,
                      color: '#FAFAFA',
                      fontSize: 12,
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-full text-sc-gray text-sm">
                Nenhum custo registrado ainda
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Client Cost Table */}
      <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-white/[0.06]">
          <h2 className="text-sm font-semibold text-sc-white">Consumo por Cliente</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-xs text-sc-gray uppercase tracking-wider border-b border-white/[0.06]">
                <th className="text-left px-6 py-3">Cliente</th>
                <th className="text-right px-6 py-3">Relatórios</th>
                <th className="text-right px-6 py-3">Custo Total</th>
                <th className="text-right px-6 py-3">Custo Médio</th>
                <th className="text-right px-6 py-3">Projeção Anual</th>
              </tr>
            </thead>
            <tbody>
              {stats.client_costs.map((c) => (
                <tr key={c.client_id} className="border-b border-white/[0.04] hover:bg-white/[0.02] transition-colors">
                  <td className="px-6 py-3 font-medium text-sc-white">{c.company_name}</td>
                  <td className="px-6 py-3 text-right text-sc-gray">{c.total_reports}</td>
                  <td className="px-6 py-3 text-right text-sc-white">${c.total_cost_usd.toFixed(2)}</td>
                  <td className="px-6 py-3 text-right text-sc-gray">${c.avg_cost_per_report.toFixed(2)}</td>
                  <td className="px-6 py-3 text-right font-semibold text-sc-teal">${c.projected_annual_cost.toFixed(0)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
