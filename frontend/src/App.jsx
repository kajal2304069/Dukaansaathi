import React, { useCallback, useEffect, useState } from 'react'
import Layout from './components/Layout'
import Assistant from './components/Assistant'
import { Toast } from './components/ui'
import Home from './pages/Home'
import Ledger from './pages/Ledger'
import Stock from './pages/Stock'
import Books from './pages/Books'
import Reminders from './pages/Reminders'
import Login from './pages/Login'
import { useApp } from './context'
import { Spinner } from './components/ui'

const PAGES = { home: Home, udhaar: Ledger, stock: Stock, books: Books, remind: Reminders }

// tiny hash router: #/udhaar?customerId=3  (keeps the phone's back button working)
function readHash() {
  const [p, q] = window.location.hash.replace(/^#\/?/, '').split('?')
  const params = {}
  new URLSearchParams(q || '').forEach((v, k) => (params[k] = /^\d+$/.test(v) ? Number(v) : v))
  return { page: PAGES[p] ? p : 'home', params }
}

export default function App() {
  const { shop, authReady } = useApp()
  const [route, setRoute] = useState(readHash)
  useEffect(() => {
    const on = () => {
      setRoute(readHash())
      window.scrollTo({ top: 0 })
    }
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])

  const nav = useCallback((page, params) => {
    const q = params && Object.keys(params).length ? '?' + new URLSearchParams(params).toString() : ''
    const next = `#/${page}${q}`
    if (window.location.hash === next) {
      setRoute({ page, params: params || {} })
      window.scrollTo({ top: 0 })
    } else window.location.hash = next
  }, [])

  if (!authReady) return <div className="min-h-full flex items-center justify-center text-brand-600"><Spinner className="w-10 h-10" /></div>
  if (!shop)
    return (
      <>
        <Login />
        <Toast />
      </>
    )

  const Page = PAGES[route.page]
  return (
    <>
      <Layout page={route.page} nav={nav}>
        <Page key={route.page + JSON.stringify(route.params)} nav={nav} params={route.params} />
      </Layout>
      <Assistant nav={nav} />
      <Toast />
    </>
  )
}
