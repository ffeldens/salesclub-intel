import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Flame, Eye, EyeOff } from 'lucide-react'
import { authAPI } from '../services/api'
import toast from 'react-hot-toast'

export default function LoginPage({ onLogin }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPw, setShowPw] = useState(false)
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    try {
      const { data } = await authAPI.login(email, password)
      const token = data.access_token
      localStorage.setItem('sc_token', token)
      const { data: user } = await authAPI.me()
      onLogin(user, token)
      navigate('/')
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Erro ao fazer login')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-sc-black flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="text-center mb-10">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-sc-red rounded-2xl mb-4">
            <Flame className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-2xl font-bold tracking-wider">
            SALES<span className="font-black">CLUB</span>
          </h1>
          <p className="text-sc-gray text-xs tracking-[0.3em] uppercase mt-1">
            Intelligence
          </p>
        </div>

        {/* Form */}
        <form
          onSubmit={handleSubmit}
          className="bg-sc-black-card border border-white/[0.06] rounded-2xl p-8 space-y-6"
        >
          <div>
            <label className="block text-xs font-medium text-sc-gray uppercase tracking-wider mb-2">
              E-mail
            </label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="w-full bg-sc-gray-dark border border-white/[0.08] rounded-xl px-4 py-3 text-sm text-sc-white placeholder-sc-gray focus:outline-none focus:border-sc-red focus:ring-1 focus:ring-sc-red transition-colors"
              placeholder="felipe.feldens@salesclube.com.br"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-sc-gray uppercase tracking-wider mb-2">
              Senha
            </label>
            <div className="relative">
              <input
                type={showPw ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full bg-sc-gray-dark border border-white/[0.08] rounded-xl px-4 py-3 text-sm text-sc-white placeholder-sc-gray focus:outline-none focus:border-sc-red focus:ring-1 focus:ring-sc-red transition-colors pr-12"
                placeholder="••••••••"
              />
              <button
                type="button"
                onClick={() => setShowPw(!showPw)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-sc-gray hover:text-sc-white transition-colors"
              >
                {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-sc-red hover:bg-sc-red-hover text-white font-semibold uppercase tracking-wider py-3 rounded-xl transition-colors disabled:opacity-50 disabled:cursor-not-allowed text-sm"
          >
            {loading ? 'Entrando...' : 'Entrar'}
          </button>
        </form>
      </div>
    </div>
  )
}
