import { useAuthStore } from '@/stores/auth.store'

export default function esPropietario(idPropietario: string): boolean {
  const authStore = useAuthStore()

  return authStore.usuario?.id === idPropietario
}
