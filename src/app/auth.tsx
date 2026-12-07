"use client";

import { createContext, FormEvent, useContext, useEffect, useState } from "react";
import { LogIn, ShoppingCart } from "lucide-react";
import { apiLogin, apiRequest, ApiUser, clearTokens, getAccessToken } from "./api-client";

type AuthContextValue = {
  logout: () => void;
  user: ApiUser | null;
  updateProfile: (user: ApiUser) => void;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth deve ser usado dentro de AuthGate");
  return context;
}

export function AuthGate({ children }: { children: React.ReactNode }) {
  const [authenticated, setAuthenticated] = useState(false);
  const [ready, setReady] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [user, setUser] = useState<ApiUser | null>(null);

  useEffect(() => {
    if (!getAccessToken()) {
      clearTokens();
      setReady(true);
      return;
    }
    apiRequest<ApiUser>("/profile/").then(currentUser => {
      setUser(currentUser);
      setAuthenticated(true);
    }).catch(() => {
      clearTokens();
      setAuthenticated(false);
    }).finally(() => setReady(true));
  }, []);

  async function login(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    try {
      const authenticatedUser = await apiLogin(email.trim(), password);
      setUser(authenticatedUser);
      setAuthenticated(true);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Não foi possível entrar.");
    }
  }

  function logout() {
    clearTokens();
    setUser(null);
    setAuthenticated(false);
  }

  if (!ready) return <main className="flex min-h-screen items-center justify-center bg-[#f4f8f3] text-sm text-[#526157]">Conectando à API...</main>;
  if (!authenticated) return <main className="flex min-h-screen items-center justify-center bg-[#f4f8f3] p-5"><div className="w-full max-w-md rounded-3xl border border-[#e1eae2] bg-white p-7 shadow-xl sm:p-9"><div className="mb-8 flex items-center gap-3"><div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#c9f36b] text-[#173c2c]"><ShoppingCart size={22} /></div><div><h1 className="text-xl font-extrabold text-[#173c2c]">Mercado Liverpoll.</h1><p className="text-xs text-[#849087]">Painel de gestão</p></div></div><div className="mb-6"><h2 className="text-2xl font-extrabold text-[#173c2c]">Acesse sua conta</h2><p className="mt-2 text-sm text-[#849087]">Entre com o usuário cadastrado no banco de dados.</p></div><form onSubmit={login} className="space-y-4"><label className="block text-sm font-semibold text-[#526157]">E-mail<input type="email" required autoComplete="username" value={email} onChange={event => setEmail(event.target.value)} placeholder="seu@email.com" className="mt-2 w-full rounded-xl border border-[#dfe7e1] px-4 py-3 font-normal outline-none focus:border-[#16865b]" /></label><label className="block text-sm font-semibold text-[#526157]">Senha<input type="password" required autoComplete="current-password" value={password} onChange={event => setPassword(event.target.value)} placeholder="Digite sua senha" className="mt-2 w-full rounded-xl border border-[#dfe7e1] px-4 py-3 font-normal outline-none focus:border-[#16865b]" /></label>{error && <p role="alert" className="rounded-xl bg-[#fff1ee] p-3 text-xs font-medium text-[#c55243]">{error}</p>}<button className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#173c2c] px-4 py-3.5 text-sm font-bold text-white transition hover:bg-[#24533e]"><LogIn size={17} /> Entrar</button></form><p className="mt-5 text-xs leading-5 text-[#849087]">A autenticação é validada pela API Django. Se o acesso de demonstração do seed foi mantido, consulte o README do backend.</p></div></main>;

  return <AuthContext.Provider value={{ logout, user, updateProfile: setUser }}>{children}</AuthContext.Provider>;
}
