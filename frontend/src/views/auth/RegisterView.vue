<script setup lang="ts">
import type { HTMLAttributes } from 'vue'

import { GalleryVerticalEnd } from 'lucide-vue-next'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Field, FieldDescription, FieldGroup, FieldLabel, FieldError } from '@/components/ui/field'
import { Input } from '@/components/ui/input'

import * as zod from 'zod'
import { toTypedSchema } from '@vee-validate/zod'
import { useField, useForm } from 'vee-validate'
import { useAuthStore } from '@/stores/auth.store'
import { useRouter } from 'vue-router'
import Spinner from '@/components/ui/spinner/Spinner.vue'

const props = defineProps<{
  class?: HTMLAttributes['class']
}>()

const schema = toTypedSchema(
  zod
    .object({
      nombre: zod
        .string()
        .min(1, 'Este campo es obligatorio')
        .min(4, 'Mínimo 4 caracteres')
        .max(20, 'Máximo 20 caracteres'),
      correo: zod.string().min(1, 'Este campo es obligatorio').email('Correo incorrecto'),
      contraseña: zod.string().min(1, 'Este campo es obligatorio').min(6, 'Mínimo 6 caracteres'),
      contraseña_repetir: zod.string().min(1, 'Este campo es obligatorio'),
      documentosLeidos: zod.boolean().refine(Boolean, 'Confirma que has leído ambos documentos.'),
    })
    .refine((data) => data.contraseña === data.contraseña_repetir, {
      message: 'Las contraseñas no coinciden',
      path: ['contraseña_repetir'],
    }),
)

const { handleSubmit, errors } = useForm({ validationSchema: schema })

const { value: nombre } = useField('nombre', undefined, { initialValue: '' })
const { value: correo } = useField('correo', undefined, { initialValue: '' })
const { value: contraseña } = useField('contraseña', undefined, { initialValue: '' })
const { value: contraseña_repetir } = useField('contraseña_repetir', undefined, {
  initialValue: '',
})
const { value: documentosLeidos } = useField('documentosLeidos', undefined, { initialValue: false })

const authStore = useAuthStore()

const router = useRouter()

const onSubmit = handleSubmit(async ({ nombre, correo, contraseña, contraseña_repetir }) => {
  const success = await authStore.registrarUsuario({
    nombre,
    correo,
    contraseña,
    contraseña_repetir,
  })

  if (success) {
    router.push({ name: 'login' })
  }
})
</script>

<template>
  <div :class="cn('flex flex-col gap-6', props.class)">
    <form @submit="onSubmit">
      <FieldGroup>
        <div class="flex flex-col items-center gap-2 text-center">
          <a href="#" class="flex flex-col items-center gap-2 font-medium">
            <div class="flex size-8 items-center justify-center rounded-md">
              <GalleryVerticalEnd class="size-6" />
            </div>

            <span class="sr-only">Zetta</span>
          </a>

          <h1 class="text-xl font-bold">Bienvenido a Zetta</h1>

          <FieldDescription>
            ¿Ya tienes una cuenta? <RouterLink :to="{ name: 'login' }">Iniciar Sesión</RouterLink>
          </FieldDescription>
        </div>

        <Field>
          <FieldLabel for="nombre"> Nombre* </FieldLabel>
          <Input id="nombre" type="text" placeholder="usuario" v-model="nombre" />
          <FieldError v-if="errors.nombre">{{ errors.nombre }}</FieldError>
        </Field>

        <Field>
          <FieldLabel for="email"> Correo* </FieldLabel>
          <Input id="email" type="email" placeholder="correo@ejemplo.com" v-model="correo" />
          <FieldError v-if="errors.correo">{{ errors.correo }}</FieldError>
        </Field>

        <Field>
          <FieldLabel for="contraseña"> Contraseña* </FieldLabel>
          <Input id="contraseña" type="password" placeholder="***********" v-model="contraseña" />
          <FieldError v-if="errors.contraseña">{{ errors.contraseña }}</FieldError>
        </Field>

        <Field>
          <FieldLabel for="contraseña-repetir"> Repetir Contraseña* </FieldLabel>
          <Input
            id="contraseña-repetir"
            type="password"
            placeholder="***********"
            v-model="contraseña_repetir"
          />
          <FieldError v-if="errors.contraseña_repetir">{{ errors.contraseña_repetir }}</FieldError>
        </Field>

        <Field>
          <div class="flex items-start gap-2">
            <Checkbox id="documentos-leidos" v-model="documentosLeidos" class="mt-0.5" />
            <FieldLabel for="documentos-leidos" class="text-muted-foreground inline font-normal">
              He leído la
              <RouterLink :to="{ name: 'privacidad' }" target="_blank" rel="noopener">
                <span class="underline">política de privacidad</span>
              </RouterLink>
              y el
              <RouterLink :to="{ name: 'avisoLegal' }" target="_blank" rel="noopener">
                <span class="underline">aviso legal</span> </RouterLink
              >.
            </FieldLabel>
          </div>
          <FieldError v-if="errors.documentosLeidos">{{ errors.documentosLeidos }}</FieldError>
        </Field>

        <Field>
          <Button type="submit" class="hover:cursor-pointer" :disabled="authStore.cargando">
            <Spinner v-if="authStore.cargando" />
            {{ !authStore.cargando ? 'Crear Cuenta' : 'Cargando...' }}
          </Button>
        </Field>
      </FieldGroup>
    </form>
  </div>
</template>
