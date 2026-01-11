'use client'

import { useState, useEffect } from 'react'
import axios from 'axios'
import { Settings, Save } from 'lucide-react'

// API URL - ALWAYS use localhost for browser, backend hostname only works in Docker network
// Browser runs on host machine, so it needs localhost
const API_URL = 'http://localhost:8000'

if (typeof window !== 'undefined') {
  console.log('ConfigPanel API_URL:', API_URL)
}

interface Config {
  provider?: string
  api_key?: string
  model_name: string
  temperature: number
  max_tokens: number
  system_prompt: string
  enabled: boolean
  // Legacy support
  gemini_api_key?: string
}

interface ConfigPanelProps {
  user: any
}

export default function ConfigPanel({ user }: ConfigPanelProps) {
  const [config, setConfig] = useState<Config>({
    provider: 'gemini',
    api_key: '',
    model_name: 'gemini-2.5-flash',
    temperature: 0.7,
    max_tokens: 2048,
    system_prompt: '',
    enabled: true,
  })
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState('')

  useEffect(() => {
    loadConfig()
  }, [])

  const getAuthToken = async () => {
    try {
      const supabase = (window as any).supabase
      if (!supabase) {
        console.error('Supabase client not found')
        return null
      }
      const { data: { session }, error } = await supabase.auth.getSession()
      if (error) {
        console.error('Error getting session:', error)
        return null
      }
      if (!session || !session.access_token) {
        console.error('No session or access token')
        return null
      }
      return session.access_token
    } catch (error) {
      console.error('Error in getAuthToken:', error)
      return null
    }
  }

  const loadConfig = async () => {
    try {
      const token = await getAuthToken()
      if (!token) return

      console.log('Loading config from:', `${API_URL}/api/config`)
      
      const response = await axios.get(`${API_URL}/api/config`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
        timeout: 10000,  // 10 second timeout
      })

      // Handle both new and legacy config formats
      const data = response.data
      setConfig({
        provider: data.provider || 'gemini',
        api_key: data.api_key || data.gemini_api_key || '',
        model_name: data.model_name || 'gemini-2.5-flash',
        temperature: data.temperature || 0.7,
        max_tokens: data.max_tokens || 2048,
        system_prompt: data.system_prompt || '',
        enabled: data.enabled !== undefined ? data.enabled : true,
        gemini_api_key: data.gemini_api_key || data.api_key || ''
      })
      setMessage('')  // Clear any previous error
    } catch (error: any) {
      console.error('Failed to load config:', error)
      const errorMsg = error.response?.data?.detail || error.message || 'Failed to load configuration'
      setMessage(`Error: ${errorMsg}`)
      // Set default config on error
      setConfig({
        provider: 'gemini',
        api_key: '',
        model_name: 'gemini-2.5-flash',
        temperature: 0.7,
        max_tokens: 2048,
        system_prompt: '',
        enabled: true,
        gemini_api_key: ''
      })
    } finally {
      setLoading(false)
    }
  }

  const saveConfig = async () => {
    if (user.role !== 'manager') {
      setMessage('Only managers can update configuration')
      return
    }

    setSaving(true)
    setMessage('')

    try {
      const token = await getAuthToken()
      if (!token) {
        throw new Error('Not authenticated')
      }

      await axios.put(
        `${API_URL}/api/config`,
        config,
        {
          headers: {
            Authorization: `Bearer ${token}`,
            'Content-Type': 'application/json',
          },
        }
      )

      setMessage('Configuration saved successfully!')
      setTimeout(() => setMessage(''), 3000)
    } catch (error: any) {
      setMessage(`Error: ${error.response?.data?.detail || error.message}`)
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow-lg p-6">
        <div className="text-center">Loading configuration...</div>
      </div>
    )
  }

  return (
    <div className="bg-white rounded-lg shadow-lg p-6">
      <div className="flex items-center gap-2 mb-4">
        <Settings className="w-5 h-5" />
        <h2 className="text-xl font-bold">Chatbot Configuration</h2>
      </div>

      {message && (
        <div
          className={`mb-4 p-3 rounded-lg ${
            message.includes('Error') || message.includes('Only managers')
              ? 'bg-red-100 text-red-700'
              : 'bg-green-100 text-green-700'
          }`}
        >
          {message}
        </div>
      )}

      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            AI Provider
          </label>
          <select
            value={config.provider || 'gemini'}
            onChange={(e) => {
              const provider = e.target.value
              setConfig({ 
                ...config, 
                provider,
                // Set default model based on provider
                model_name: provider === 'gemini' ? 'gemini-2.5-flash' : 
                           provider === 'openai' ? 'gpt-4' :
                           provider === 'anthropic' ? 'claude-3-opus' : config.model_name
              })
            }}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="gemini">Google Gemini</option>
            <option value="openai">OpenAI (Coming Soon)</option>
            <option value="anthropic">Anthropic Claude (Coming Soon)</option>
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            API Key
          </label>
          <input
            type="password"
            value={config.api_key || config.gemini_api_key || ''}
            onChange={(e) => setConfig({ ...config, api_key: e.target.value, gemini_api_key: e.target.value })}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder={`Enter ${config.provider || 'Gemini'} API key`}
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Model Name
          </label>
          <input
            type="text"
            value={config.model_name}
            onChange={(e) => setConfig({ ...config, model_name: e.target.value })}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder={config.provider === 'gemini' ? 'e.g., gemini-2.5-flash, gemini-pro' : 'Enter model name'}
          />
          <p className="text-xs text-gray-500 mt-1">
            {config.provider === 'gemini' && 'Examples: gemini-2.5-flash, gemini-pro, gemini-1.5-pro'}
            {config.provider === 'openai' && 'Examples: gpt-4, gpt-3.5-turbo, gpt-4-turbo'}
            {config.provider === 'anthropic' && 'Examples: claude-3-opus, claude-3-sonnet, claude-3-haiku'}
          </p>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Temperature (0-2)
            </label>
            <input
              type="number"
              min="0"
              max="2"
              step="0.1"
              value={config.temperature}
              onChange={(e) => setConfig({ ...config, temperature: parseFloat(e.target.value) })}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Max Tokens
            </label>
            <input
              type="number"
              min="1"
              value={config.max_tokens}
              onChange={(e) => setConfig({ ...config, max_tokens: parseInt(e.target.value) })}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            System Prompt
          </label>
          <textarea
            value={config.system_prompt}
            onChange={(e) => setConfig({ ...config, system_prompt: e.target.value })}
            rows={4}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder="Custom system prompt for the chatbot..."
          />
        </div>

        <div className="flex items-center gap-2">
          <input
            type="checkbox"
            id="enabled"
            checked={config.enabled}
            onChange={(e) => setConfig({ ...config, enabled: e.target.checked })}
            className="w-4 h-4"
          />
          <label htmlFor="enabled" className="text-sm font-medium text-gray-700">
            Enable Chatbot
          </label>
        </div>

        {user.role === 'manager' && (
          <button
            onClick={saveConfig}
            disabled={saving}
            className="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
          >
            <Save className="w-4 h-4" />
            {saving ? 'Saving...' : 'Save Configuration'}
          </button>
        )}

        {user.role !== 'manager' && (
          <p className="text-sm text-gray-500 text-center">
            Only managers can update configuration
          </p>
        )}
      </div>
    </div>
  )
}

