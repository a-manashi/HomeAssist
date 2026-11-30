import { create } from 'zustand'

interface AppState {
  appName: string
  isReady: boolean
  setReady: (ready: boolean) => void
}

export const useAppStore = create<AppState>((set) => ({
  appName: 'HomeAssist',
  isReady: true,
  setReady: (ready) => set({ isReady: ready }),
}))
