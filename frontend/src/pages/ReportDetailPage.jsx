import React, { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  ArrowLeft, Download, Send, Clock, Bot,
  TrendingUp, ShieldAlert, Newspaper, BarChart3,
  Target, Lightbulb, Users, ChevronRight, Brain,
} from 'lucide-react'
import { reportsAPI } from '../services/api'
import toast from 'react-hot-toast'
import { format } from 'date-fns'
import { ptBR } from 'date-fns/locale'

const CHAPTER_ICONS = {
  economicos: '📊', concorrentes: '🎯', tecnologia: '⚡',
  clima: '🌍', geopolitico: '🏛️', demograficos: '👥',
}
const CHAPTER_NAMES = {
  economicos: 'Indicadores Econômicos', concorrentes: 'Movimentos dos Concorrentes',
  tecnologia: 'Tendências Tecnológicas', clima: 'Fatores Climáticos e Ambientais',
  geopolitico: 'Cenário Geopolítico', demograficos: 'Tendências Demográficas',
}

function formatBrl(value) {
  try {
    const v = parseFloat(value)
    if (isNaN(v)) return String(value)
    if (v >= 1) return `R$ ${v.toFixed(1)} bi`
    return `R$ ${(v * 1000).toFixed(0)} mi`
  } catch { return String(value) }
}

function TrendsReportView({ report }) {
  const d = report.sizing_data || {}
  const landscape = d.search_landscape || {}
  const trendAnalysis = d.trend_analysis || {}
  const competitors = d.competitive_digital_analysis || []
  const contentOpps = d.content_opportunities || []
  const threats = d.digital_threats || []
  const geo = d.geo_analysis || {}
  const recommendations = d.recommendations || []

  const severityColor = (s) => {
    const map = { 'Alta': 'text-red-400', 'Média': 'text-yellow-400', 'Baixa': 'text-gray-400' }
    return map[s] || 'text-gray-400'
  }
  const effortColor = (e) => {
    const map = { 'Alto': 'text-red-400', 'Médio': 'text-yellow-400', 'Baixo': 'text-green-400' }
    return map[e] || 'text-gray-400'
  }

  return (
    <div className="space-y-6">
      {/* Executive Summary */}
      <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
        <h2 className="text-base font-bold text-blue-400 mb-3">Sumário Executivo</h2>
        <div className="text-sm text-sc-white/80 leading-relaxed whitespace-pre-line">
          {report.executive_summary}
        </div>
      </div>

      {/* Search Landscape */}
      {landscape.overview && (
        <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
          <h2 className="text-base font-bold text-blue-400 mb-3 flex items-center gap-2">
            <Target className="w-5 h-5" /> Panorama de Buscas
          </h2>
          <p className="text-sm text-sc-white/80 mb-3">{landscape.overview}</p>
          {landscape.total_search_volume_trend && (
            <p className="text-xs text-sc-gray mb-4"><strong className="text-sc-white">Tendência de volume:</strong> {landscape.total_search_volume_trend}</p>
          )}

          {/* Dominant Players */}
          {landscape.dominant_players?.length > 0 && (
            <>
              <h3 className="text-xs font-bold text-sc-gray uppercase tracking-wider mb-3">Principais Players</h3>
              <div className="space-y-2 mb-4">
                {landscape.dominant_players.map((p, i) => (
                  <div key={i} className="bg-white/[0.02] border border-white/[0.04] rounded-xl px-4 py-3 flex items-center justify-between">
                    <div>
                      <div className="text-sm font-semibold text-sc-white">{p.domain}</div>
                      <div className="text-xs text-sc-gray">{p.analysis}</div>
                    </div>
                    <span className={`text-xs font-bold ${p.strength === 'Alta' ? 'text-green-400' : p.strength === 'Média' ? 'text-yellow-400' : 'text-red-400'}`}>
                      {p.strength}
                    </span>
                  </div>
                ))}
              </div>
            </>
          )}

          {/* Keyword Opportunities */}
          {landscape.keyword_opportunities?.length > 0 && (
            <>
              <h3 className="text-xs font-bold text-sc-gray uppercase tracking-wider mb-3">Oportunidades de Keywords</h3>
              <div className="space-y-2">
                {landscape.keyword_opportunities.map((opp, i) => (
                  <div key={i} className="bg-white/[0.02] border border-white/[0.04] rounded-xl px-4 py-3">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-sm font-semibold text-blue-400">{opp.keyword}</span>
                      <span className="text-[9px] uppercase tracking-wider px-1.5 py-0.5 rounded bg-blue-400/10 text-blue-300">{opp.opportunity_type}</span>
                    </div>
                    <p className="text-xs text-sc-gray">{opp.recommendation}</p>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      )}

      {/* Trend Analysis */}
      {(trendAnalysis.rising_topics || trendAnalysis.declining_topics) && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-5">
            <h3 className="text-xs font-bold text-green-400 mb-3 flex items-center gap-1.5 uppercase tracking-wider">
              <TrendingUp className="w-3.5 h-3.5" /> Temas em Ascensão
            </h3>
            <div className="space-y-3">
              {(trendAnalysis.rising_topics || []).map((t, i) => (
                <div key={i} className="border-l-2 border-green-400/30 pl-3">
                  <div className="text-xs font-semibold text-sc-white">{t.topic}</div>
                  <div className="text-[10px] text-sc-gray mt-0.5">{t.growth_signal}</div>
                  <div className="text-[10px] text-green-400/70 mt-0.5">{t.action}</div>
                </div>
              ))}
            </div>
          </div>
          <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-5">
            <h3 className="text-xs font-bold text-red-400 mb-3 flex items-center gap-1.5 uppercase tracking-wider">
              <ShieldAlert className="w-3.5 h-3.5" /> Temas em Declínio
            </h3>
            <div className="space-y-3">
              {(trendAnalysis.declining_topics || []).map((t, i) => (
                <div key={i} className="border-l-2 border-red-400/30 pl-3">
                  <div className="text-xs font-semibold text-sc-white">{t.topic}</div>
                  <div className="text-[10px] text-sc-gray mt-0.5">{t.signal}</div>
                  <div className="text-[10px] text-red-400/70 mt-0.5">{t.implication}</div>
                </div>
              ))}
            </div>
            {trendAnalysis.seasonal_patterns?.length > 0 && (
              <div className="mt-4 pt-3 border-t border-white/[0.06]">
                <h4 className="text-[10px] font-bold text-sc-gray uppercase tracking-wider mb-2">Padrões Sazonais</h4>
                {trendAnalysis.seasonal_patterns.map((p, i) => (
                  <p key={i} className="text-[10px] text-sc-white/60 mb-1">• {p}</p>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Competitive Digital Analysis */}
      {competitors.length > 0 && (
        <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
          <h2 className="text-base font-bold text-purple-400 mb-4 flex items-center gap-2">
            <Users className="w-5 h-5" /> Análise Competitiva Digital
          </h2>
          <div className="space-y-4">
            {competitors.map((c, i) => (
              <div key={i} className="bg-white/[0.02] border border-white/[0.04] rounded-xl p-4">
                <div className="flex items-center justify-between mb-2">
                  <div>
                    <span className="text-sm font-semibold text-sc-white">{c.competitor}</span>
                    <span className="text-xs text-sc-gray ml-2">{c.domain}</span>
                  </div>
                  <div className="bg-purple-400/10 px-2 py-1 rounded">
                    <span className="text-xs font-bold text-purple-400">{c.digital_strength}/10</span>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2 text-[10px]">
                  <div><span className="text-sc-gray">SEO:</span> <span className="text-sc-white/70">{c.seo_position}</span></div>
                  <div><span className="text-sc-gray">Conteúdo:</span> <span className="text-sc-white/70">{c.content_strategy}</span></div>
                  <div><span className="text-sc-gray">Mídia paga:</span> <span className="text-sc-white/70">{c.paid_presence}</span></div>
                  <div><span className="text-sc-gray">Diferencial:</span> <span className="text-sc-white/70">{c.key_differentiator}</span></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Content Opportunities */}
      {contentOpps.length > 0 && (
        <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
          <h2 className="text-base font-bold text-green-400 mb-4">Oportunidades de Conteúdo</h2>
          <div className="space-y-3">
            {contentOpps.map((opp, i) => (
              <div key={i} className="bg-white/[0.02] border border-white/[0.04] rounded-xl p-4">
                <div className="flex items-center gap-2 mb-2">
                  <span className="text-sm font-semibold text-sc-white">{opp.title}</span>
                  <span className="text-[9px] uppercase tracking-wider px-1.5 py-0.5 rounded bg-blue-400/10 text-blue-300">{opp.type}</span>
                  <span className={`text-[9px] uppercase tracking-wider px-1.5 py-0.5 rounded ${opp.estimated_impact === 'Alto' ? 'bg-green-400/10 text-green-400' : opp.estimated_impact === 'Médio' ? 'bg-yellow-400/10 text-yellow-400' : 'bg-gray-400/10 text-gray-400'}`}>
                    {opp.estimated_impact}
                  </span>
                </div>
                <p className="text-xs text-sc-white/70 mb-1">{opp.description}</p>
                <div className="flex flex-wrap gap-1 mt-2">
                  {(opp.target_keywords || []).map((kw, j) => (
                    <span key={j} className="text-[9px] px-1.5 py-0.5 rounded bg-white/[0.04] text-blue-300">{kw}</span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Digital Threats */}
      {threats.length > 0 && (
        <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
          <h2 className="text-base font-bold text-red-400 mb-3 flex items-center gap-2">
            <ShieldAlert className="w-5 h-5" /> Ameaças Digitais
          </h2>
          <div className="space-y-3">
            {threats.map((t, i) => (
              <div key={i} className="border-l-2 border-red-400/30 pl-4">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-sm font-semibold text-sc-white">{t.threat}</span>
                  <span className={`text-[9px] font-bold ${severityColor(t.severity)}`}>{t.severity}</span>
                </div>
                <p className="text-xs text-sc-white/70">{t.description}</p>
                <p className="text-[10px] text-sc-gray mt-1"><strong>Mitigação:</strong> {t.mitigation}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* GEO — Generative Engine Optimization */}
      {(geo.overview || geo.findings?.length > 0) && (
        <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
          <h2 className="text-base font-bold text-purple-400 mb-4 flex items-center gap-2">
            <Brain className="w-5 h-5" /> Presença em IA Generativa (GEO)
          </h2>

          {/* Visibility Score */}
          {geo.client_visibility_score !== undefined && (
            <div className="flex items-center gap-3 mb-4">
              <div className={`text-3xl font-black ${geo.client_visibility_score >= 7 ? 'text-green-400' : geo.client_visibility_score >= 4 ? 'text-yellow-400' : 'text-red-400'}`}>
                {geo.client_visibility_score}/10
              </div>
              <div className="text-xs text-sc-gray">Visibility Score — presença em respostas de ChatGPT e Claude</div>
            </div>
          )}

          {/* Overview */}
          {geo.overview && (
            <p className="text-sm text-sc-white/80 mb-4 leading-relaxed">{geo.overview}</p>
          )}

          {/* Findings */}
          {geo.findings?.length > 0 && (
            <div className="mb-4">
              <h3 className="text-xs font-bold text-sc-gray uppercase tracking-wider mb-3">Achados por Entidade</h3>
              <div className="space-y-2">
                {geo.findings.map((f, i) => (
                  <div key={i} className="bg-white/[0.02] border border-white/[0.04] rounded-xl px-4 py-3">
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-sm font-semibold text-sc-white">{f.entity}</span>
                      <span className={`text-[9px] uppercase tracking-wider font-bold px-1.5 py-0.5 rounded ${
                        f.visibility?.toLowerCase() === 'alta' ? 'bg-green-400/10 text-green-400' :
                        f.visibility?.toLowerCase() === 'média' ? 'bg-yellow-400/10 text-yellow-400' :
                        'bg-red-400/10 text-red-400'
                      }`}>
                        {f.visibility}
                      </span>
                    </div>
                    <p className="text-xs text-sc-gray">{f.implication}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Optimization Actions */}
          {geo.optimization_actions?.length > 0 && (
            <div>
              <h3 className="text-xs font-bold text-sc-gray uppercase tracking-wider mb-3">Ações de Otimização para IA</h3>
              <div className="space-y-2">
                {geo.optimization_actions.map((act, i) => (
                  <div key={i} className="flex gap-3 items-start">
                    <span className="shrink-0 w-6 h-6 rounded-full bg-purple-400/10 text-purple-400 flex items-center justify-center text-xs font-bold">
                      {i + 1}
                    </span>
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-sm font-semibold text-sc-white">{act.action}</span>
                        <span className={`text-[9px] font-bold ${
                          act.priority?.toLowerCase() === 'alta' ? 'text-red-400' :
                          act.priority?.toLowerCase() === 'média' ? 'text-yellow-400' : 'text-green-400'
                        }`}>
                          {act.priority}
                        </span>
                      </div>
                      {act.expected_impact && (
                        <p className="text-[10px] text-purple-300">{act.expected_impact}</p>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Recommendations */}
      {recommendations.length > 0 && (
        <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
          <h2 className="text-base font-bold text-sc-red mb-3">Recomendações Estratégicas</h2>
          <div className="space-y-3">
            {[...recommendations].sort((a, b) => (a.priority || 99) - (b.priority || 99)).map((rec, i) => (
              <div key={i} className="flex gap-3 items-start">
                <span className="shrink-0 w-6 h-6 rounded-full bg-blue-400/10 text-blue-400 flex items-center justify-center text-xs font-bold">
                  {rec.priority || i + 1}
                </span>
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-sm font-semibold text-sc-white">{rec.title}</span>
                    <span className="text-[9px] uppercase tracking-wider px-1.5 py-0.5 rounded bg-white/[0.04] text-sc-gray">{rec.area}</span>
                    <span className={`text-[9px] font-bold ${effortColor(rec.effort)}`}>Esforço: {rec.effort}</span>
                  </div>
                  <p className="text-xs text-sc-white/70">{rec.description}</p>
                  {rec.expected_impact && (
                    <p className="text-[10px] text-green-400 mt-1">{rec.expected_impact}</p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function SizingReportView({ report }) {
  const sizing = report.sizing_data || {}
  const tam = sizing.tam || {}
  const sam = sizing.sam || {}
  const som = sizing.som || {}
  const dynamics = sizing.market_dynamics || {}
  const landscape = sizing.competitive_landscape || {}
  const projections = sizing.projections || {}

  return (
    <div className="space-y-6">
      {/* Executive Summary */}
      <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
        <h2 className="text-base font-bold text-sc-teal mb-3">Sumário Executivo</h2>
        <div className="text-sm text-sc-white/80 leading-relaxed whitespace-pre-line">
          {report.executive_summary}
        </div>
      </div>

      {/* Funnel Visual */}
      <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
        <h2 className="text-base font-bold text-sc-teal mb-6 flex items-center gap-2">
          <BarChart3 className="w-5 h-5" /> TAM / SAM / SOM
        </h2>
        <div className="flex flex-col items-center gap-3">
          {/* TAM */}
          <div className="w-full bg-sc-red/15 border border-sc-red/30 rounded-xl p-5 text-center">
            <div className="text-[10px] uppercase tracking-widest text-sc-red font-bold mb-1">TAM — Total Addressable Market</div>
            <div className="text-2xl font-black text-sc-red">{formatBrl(tam.value_brl_billions)}</div>
            <div className="text-xs text-sc-gray mt-1">Crescimento: {tam.growth_rate_percent || 'N/D'}% a.a.</div>
          </div>
          <ChevronRight className="w-5 h-5 text-sc-gray rotate-90" />
          {/* SAM */}
          <div className="w-4/5 bg-sc-red/10 border border-sc-red/20 rounded-xl p-5 text-center">
            <div className="text-[10px] uppercase tracking-widest text-red-400 font-bold mb-1">SAM — Serviceable Addressable Market</div>
            <div className="text-2xl font-black text-red-400">{formatBrl(sam.value_brl_billions)}</div>
            <div className="text-xs text-sc-gray mt-1">Crescimento: {sam.growth_rate_percent || 'N/D'}% a.a.</div>
          </div>
          <ChevronRight className="w-5 h-5 text-sc-gray rotate-90" />
          {/* SOM */}
          <div className="w-3/5 bg-sc-teal/10 border border-sc-teal/30 rounded-xl p-5 text-center">
            <div className="text-[10px] uppercase tracking-widest text-sc-teal font-bold mb-1">SOM — Serviceable Obtainable Market</div>
            <div className="text-2xl font-black text-sc-teal">{formatBrl(som.value_brl_billions)}</div>
            <div className="text-xs text-sc-gray mt-1">Crescimento: {som.growth_rate_percent || 'N/D'}% a.a.</div>
          </div>
        </div>
      </div>

      {/* TAM/SAM/SOM Detail Cards */}
      {[
        { key: 'tam', data: tam, color: 'sc-red', label: 'TAM' },
        { key: 'sam', data: sam, color: 'red-400', label: 'SAM' },
        { key: 'som', data: som, color: 'sc-teal', label: 'SOM' },
      ].map(({ key, data: section, color, label }) => (
        section.description && (
          <div key={key} className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
            <h2 className={`text-base font-bold text-${color} mb-3`}>{section.label || label}</h2>
            <p className="text-sm text-sc-white/80 mb-4">{section.description}</p>

            <div className="grid grid-cols-3 gap-3 mb-4">
              <div className="bg-white/[0.02] rounded-lg p-3 text-center">
                <div className="text-[10px] text-sc-gray uppercase">Valor (BRL)</div>
                <div className="text-sm font-bold text-sc-white">{formatBrl(section.value_brl_billions)}</div>
              </div>
              <div className="bg-white/[0.02] rounded-lg p-3 text-center">
                <div className="text-[10px] text-sc-gray uppercase">Valor (USD)</div>
                <div className="text-sm font-bold text-sc-white">US$ {section.value_usd_billions ? `${parseFloat(section.value_usd_billions).toFixed(1)} bi` : 'N/D'}</div>
              </div>
              <div className="bg-white/[0.02] rounded-lg p-3 text-center">
                <div className="text-[10px] text-sc-gray uppercase">Crescimento</div>
                <div className="text-sm font-bold text-green-400">{section.growth_rate_percent || 'N/D'}%</div>
              </div>
            </div>

            {section.methodology && (
              <div className="mb-3">
                <div className="text-[10px] text-sc-gray uppercase tracking-wider mb-1 font-bold">Metodologia</div>
                <p className="text-xs text-sc-white/70">{section.methodology}</p>
              </div>
            )}

            {(section.key_assumptions || section.filters_applied || []).length > 0 && (
              <div className="mb-3">
                <div className="text-[10px] text-sc-gray uppercase tracking-wider mb-1 font-bold">
                  {section.key_assumptions ? 'Premissas' : 'Filtros'}
                </div>
                <ul className="space-y-1">
                  {(section.key_assumptions || section.filters_applied).map((item, i) => (
                    <li key={i} className="text-xs text-sc-white/60 pl-3 border-l border-white/10">{item}</li>
                  ))}
                </ul>
              </div>
            )}

            {section.capture_strategy && (
              <div className="bg-sc-teal/5 border border-sc-teal/20 rounded-lg p-3 mt-3">
                <div className="text-[10px] text-sc-teal uppercase tracking-wider mb-1 font-bold">Estratégia de Captura</div>
                <p className="text-xs text-sc-white/70">{section.capture_strategy}</p>
              </div>
            )}

            {section.sources && section.sources.length > 0 && (
              <div className="mt-3 text-[10px] text-sc-gray">
                <span className="font-bold">Fontes:</span> {section.sources.join(' · ')}
              </div>
            )}
          </div>
        )
      ))}

      {/* Market Dynamics */}
      {(dynamics.drivers || dynamics.barriers || dynamics.trends) && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-5">
            <h3 className="text-xs font-bold text-green-400 mb-3 flex items-center gap-1.5 uppercase tracking-wider">
              <TrendingUp className="w-3.5 h-3.5" /> Drivers
            </h3>
            <ul className="space-y-2">
              {(dynamics.drivers || []).map((d, i) => (
                <li key={i} className="text-xs text-sc-white/70 pl-3 border-l-2 border-green-400/30">{d}</li>
              ))}
            </ul>
          </div>
          <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-5">
            <h3 className="text-xs font-bold text-red-400 mb-3 flex items-center gap-1.5 uppercase tracking-wider">
              <ShieldAlert className="w-3.5 h-3.5" /> Barreiras
            </h3>
            <ul className="space-y-2">
              {(dynamics.barriers || []).map((b, i) => (
                <li key={i} className="text-xs text-sc-white/70 pl-3 border-l-2 border-red-400/30">{b}</li>
              ))}
            </ul>
          </div>
          <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-5">
            <h3 className="text-xs font-bold text-sc-teal mb-3 flex items-center gap-1.5 uppercase tracking-wider">
              <Lightbulb className="w-3.5 h-3.5" /> Tendências
            </h3>
            <ul className="space-y-2">
              {(dynamics.trends || []).map((t, i) => (
                <li key={i} className="text-xs text-sc-white/70 pl-3 border-l-2 border-sc-teal/30">{t}</li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {/* Competitive Landscape */}
      {landscape.top_players && landscape.top_players.length > 0 && (
        <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
          <h2 className="text-base font-bold text-sc-red mb-3 flex items-center gap-2">
            <Target className="w-5 h-5" /> Landscape Competitivo
          </h2>
          <div className="flex gap-4 mb-4 text-xs text-sc-gray">
            <span>Players estimados: <strong className="text-sc-white">{landscape.total_players_estimate || 'N/D'}</strong></span>
            <span>Concentração: <strong className="text-sc-white">{landscape.market_concentration || 'N/D'}</strong></span>
          </div>
          <div className="space-y-2">
            {landscape.top_players.map((p, i) => (
              <div key={i} className="bg-white/[0.02] border border-white/[0.04] rounded-xl px-4 py-3 flex items-center justify-between">
                <div>
                  <div className="text-sm font-semibold text-sc-white">{p.name}</div>
                  <div className="text-xs text-sc-gray">{p.positioning}</div>
                </div>
                <div className="text-sm font-bold text-sc-red">{p.estimated_share_percent}%</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Projections */}
      {projections.year_1 && (
        <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
          <h2 className="text-base font-bold text-sc-teal mb-4">Projeções (1, 3 e 5 anos)</h2>
          {projections.cagr_percent && (
            <div className="text-xs text-sc-gray mb-4">CAGR estimado: <strong className="text-sc-white">{projections.cagr_percent}%</strong></div>
          )}
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-white/[0.08]">
                  <th className="text-left py-2 text-sc-gray font-medium"></th>
                  <th className="text-center py-2 text-sc-gray font-medium">Ano 1</th>
                  <th className="text-center py-2 text-sc-gray font-medium">Ano 3</th>
                  <th className="text-center py-2 text-sc-gray font-medium">Ano 5</th>
                </tr>
              </thead>
              <tbody>
                {['tam', 'sam', 'som'].map((key) => (
                  <tr key={key} className="border-b border-white/[0.04]">
                    <td className={`py-2.5 font-bold ${key === 'tam' ? 'text-sc-red' : key === 'sam' ? 'text-red-400' : 'text-sc-teal'}`}>
                      {key.toUpperCase()}
                    </td>
                    <td className="text-center py-2.5 text-sc-white">{formatBrl(projections.year_1?.[`${key}_brl_billions`])}</td>
                    <td className="text-center py-2.5 text-sc-white">{formatBrl(projections.year_3?.[`${key}_brl_billions`])}</td>
                    <td className="text-center py-2.5 text-sc-white">{formatBrl(projections.year_5?.[`${key}_brl_billions`])}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Recommendations */}
      {sizing.recommendations && sizing.recommendations.length > 0 && (
        <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
          <h2 className="text-base font-bold text-sc-red mb-3">Recomendações Estratégicas</h2>
          <div className="space-y-3">
            {sizing.recommendations.map((rec, i) => (
              <div key={i} className="flex gap-3 items-start">
                <span className="shrink-0 w-6 h-6 rounded-full bg-sc-red/10 text-sc-red flex items-center justify-center text-xs font-bold">{i + 1}</span>
                <p className="text-sm text-sc-white/80">{rec}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

export default function ReportDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    reportsAPI.get(id)
      .then((res) => setReport(res.data))
      .catch(() => toast.error('Erro ao carregar relatório'))
      .finally(() => setLoading(false))
  }, [id])

  if (loading) {
    return (
      <div className="flex justify-center py-20">
        <div className="animate-pulse-red w-3 h-3 bg-sc-red rounded-full" />
      </div>
    )
  }

  if (!report) return <div className="text-sc-gray text-center mt-20">Relatório não encontrado</div>

  const isSizing = report.report_type === 'sizing'
  const isTrends = report.report_type === 'trends'

  // Group sections by chapter (for intelligence reports)
  const chapters = {}
  if (!isSizing && !isTrends) {
    report.sections.forEach((s) => {
      if (!chapters[s.chapter]) chapters[s.chapter] = []
      chapters[s.chapter].push(s)
    })
  }

  const handleSend = async () => {
    try {
      await reportsAPI.send(report.id)
      toast.success('Relatório sendo reenviado')
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Erro ao enviar')
    }
  }

  return (
    <div className="space-y-6 max-w-4xl">
      {/* Header */}
      <div className="flex items-start gap-4">
        <button onClick={() => navigate(-1)} className="p-2 rounded-xl hover:bg-white/[0.04] text-sc-gray hover:text-sc-white transition-colors mt-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold">{report.title}</h1>
            {isSizing && (
              <span className="text-[9px] uppercase tracking-wider font-medium px-2 py-0.5 rounded bg-sc-teal/10 text-sc-teal">
                TAM/SAM/SOM
              </span>
            )}
            {isTrends && (
              <span className="text-[9px] uppercase tracking-wider font-medium px-2 py-0.5 rounded bg-blue-400/10 text-blue-400">
                DIGITAL
              </span>
            )}
          </div>
          <div className="flex items-center gap-4 mt-1 text-xs text-sc-gray flex-wrap">
            <span className="flex items-center gap-1">
              <Clock className="w-3 h-3" />
              {format(new Date(report.created_at), "dd MMM yyyy 'às' HH:mm", { locale: ptBR })}
            </span>
            {report.ai_provider_used && (
              <span className="flex items-center gap-1">
                <Bot className="w-3 h-3" /> via {report.ai_provider_used}
              </span>
            )}
            {report.generation_time_seconds && (
              <span>{report.generation_time_seconds.toFixed(1)}s</span>
            )}
          </div>
        </div>
        <div className="flex gap-2 shrink-0">
          {report.pdf_path && (
            <a href={reportsAPI.downloadUrl(report.id)} target="_blank"
              className="flex items-center gap-2 bg-sc-gray-dark border border-white/[0.08] text-sc-white px-4 py-2 rounded-xl text-xs hover:bg-white/[0.08] transition-colors">
              <Download className="w-3.5 h-3.5" /> PDF
            </a>
          )}
          <button onClick={handleSend}
            className="flex items-center gap-2 bg-sc-red hover:bg-sc-red-hover text-white px-4 py-2 rounded-xl text-xs font-semibold transition-colors">
            <Send className="w-3.5 h-3.5" /> Enviar
          </button>
        </div>
      </div>

      {/* Conditional render based on report type */}
      {isTrends ? (
        <TrendsReportView report={report} />
      ) : isSizing ? (
        <SizingReportView report={report} />
      ) : (
        <>
          {/* Executive Summary */}
          <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
            <h2 className="text-base font-bold text-sc-red mb-3">Sumário Executivo</h2>
            <div className="flex gap-4 mb-4 text-xs text-sc-gray">
              <span><strong className="text-sc-white">Mercado:</strong> {report.market_evaluated}</span>
              <span><strong className="text-sc-white">Período:</strong> {format(new Date(report.analysis_period_start), "dd/MM/yy")} — {format(new Date(report.analysis_period_end), "dd/MM/yy")}</span>
            </div>
            <div className="text-sm text-sc-white/80 leading-relaxed whitespace-pre-line">
              {report.executive_summary}
            </div>
          </div>

          {/* Chapters */}
          {Object.entries(chapters).map(([key, sections]) => (
            <div key={key} className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
              <h2 className="text-base font-bold mb-4 flex items-center gap-2">
                <span>{CHAPTER_ICONS[key] || '📋'}</span>
                <span className="text-sc-red">{CHAPTER_NAMES[key] || key}</span>
              </h2>
              <div className="space-y-4">
                {sections.sort((a, b) => a.order - b.order).map((s, i) => (
                  <div key={s.id} className="border-l-2 border-sc-red/30 pl-4">
                    <div className="text-sm font-semibold text-sc-white mb-1">
                      Acontecimento {i + 1}
                    </div>
                    <p className="text-sm text-sc-white/80 mb-2">{s.event_description}</p>
                    <div className="bg-white/[0.02] rounded-lg px-3 py-2">
                      <span className="text-[10px] text-sc-teal uppercase tracking-wider font-medium">Insight</span>
                      <p className="text-xs text-sc-gray mt-1">{s.insight}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}

          {/* OT Review */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
              <h2 className="text-sm font-bold text-green-400 mb-3 flex items-center gap-2">
                <TrendingUp className="w-4 h-4" /> Oportunidades
              </h2>
              <ul className="space-y-2">
                {report.opportunities.map((o, i) => (
                  <li key={i} className="text-xs text-sc-white/80 pl-3 border-l-2 border-green-400/30">
                    {o}
                  </li>
                ))}
              </ul>
            </div>
            <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
              <h2 className="text-sm font-bold text-red-400 mb-3 flex items-center gap-2">
                <ShieldAlert className="w-4 h-4" /> Ameaças
              </h2>
              <ul className="space-y-2">
                {report.threats.map((t, i) => (
                  <li key={i} className="text-xs text-sc-white/80 pl-3 border-l-2 border-red-400/30">
                    {t}
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {/* Top News */}
          {report.top_news.length > 0 && (
            <div className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-6">
              <h2 className="text-base font-bold text-sc-red mb-4 flex items-center gap-2">
                <Newspaper className="w-5 h-5" /> Principais Notícias
              </h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {report.top_news.map((n, i) => (
                  <div key={i} className="bg-white/[0.02] border border-white/[0.04] rounded-xl p-4">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-[9px] uppercase tracking-wider font-bold px-1.5 py-0.5 rounded bg-sc-red/10 text-sc-red">
                        {n.related_to || 'mercado'}
                      </span>
                      <span className="text-[9px] uppercase tracking-wider text-sc-gray">
                        {n.scope === 'brasil' ? '🇧🇷' : '🌎'} {n.scope}
                      </span>
                    </div>
                    <h3 className="text-xs font-semibold text-sc-white mb-1">{n.title}</h3>
                    <p className="text-[10px] text-sc-gray mb-1">{n.source} — {n.date}</p>
                    <p className="text-xs text-sc-white/60">{n.summary}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}
