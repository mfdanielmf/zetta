<script setup lang="ts">
import CrearCarpetaDialog from '@/components/folders/CrearCarpetaDialog.vue'
import Button from '@/components/ui/button/Button.vue'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
  DropdownMenuGroup,
} from '@/components/ui/dropdown-menu'
import {
  Pagination,
  PaginationContent,
  PaginationEllipsis,
  PaginationFirst,
  PaginationItem,
  PaginationLast,
  PaginationNext,
  PaginationPrevious,
} from '@/components/ui/pagination'
import { useToggleFavoriteMultiple } from '@/queries/useFavoritesQuery'

import {
  Table,
  TableBody,
  TableCaption,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'

import { useCreateFolderAnidada, useUploadFileFolder } from '@/queries/useFoldersQuery'
import { useGetFolderItems } from '@/queries/useItemsQuery'
import { useShareFile } from '@/queries/useSharedFilesQuery'
import { useShareFolder } from '@/queries/useSharedFoldersQuery'
import {
  downloadFileService,
  formatDateService,
  formatearTamañoService,
} from '@/services/file.services'

import config from '@/config/config'
import { downloadFolderService } from '@/services/folder.services'
import { useFolderStore } from '@/stores/folder.store'
import getIconExtension from '@/utils/iconMap'
import {
  Download,
  Ellipsis,
  Folder,
  FolderPlus,
  GripVertical,
  Plus,
  SearchIcon,
  Share2,
  Star,
  Trash2,
  Upload,
} from 'lucide-vue-next'
import { computed, defineAsyncComponent, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { toast } from 'vue-sonner'
import { useSelectedStore } from '@/stores/selected.store'
import { useMoveSelectedTrash, useShareMultiple } from '@/queries/useMultipleQuery'
import Checkbox from '@/components/ui/checkbox/Checkbox.vue'
import Spinner from '@/components/ui/spinner/Spinner.vue'
import { useDownloadStore } from '@/stores/download.store'
import { downloadMultipleService } from '@/services/multiple.services'
import { InputGroup, InputGroupAddon, InputGroupInput } from '@/components/ui/input-group'
import { useDebounceFn } from '@vueuse/core'
import { useArrastrarItem } from '@/composables/useArrastrarItem'
import type { ItemMultipleRequest } from '@/api/types/types'
import esPropietario from '@/utils/esPropietario'

const ArchivoDialog = defineAsyncComponent(() => import('@/components/files/ArchivoDialog.vue'))
const CompartirCarpetaDialog = defineAsyncComponent(
  () => import('@/components/folders/CompartirCarpetaDialog.vue'),
)
const CompartirArchivoDialog = defineAsyncComponent(
  () => import('@/components/files/CompartirArchivoDialog.vue'),
)
const CompartirMultipleDialog = defineAsyncComponent(
  () => import('@/components/multiple/CompartirMultipleDialog.vue'),
)

const route = useRoute()
const router = useRouter()
const folderStore = useFolderStore()
const selectedStore = useSelectedStore()
const downloadStore = useDownloadStore()

const idCarpeta = computed(() => route.params.id as string)

const noData = computed(() => {
  if (!dataItems.value || dataItems.value.total < 1) {
    return true
  }

  return false
})

const todosSeleccionados = computed(() => {
  return (
    dataItems.value?.items &&
    dataItems.value.items.length > 0 &&
    selectedStore.itemsSeleccionados.length === dataItems.value.items.length
  )
})

const mutacionSubir = useUploadFileFolder()
const {
  mutateAsync: mutateCreate,
  isSuccess: successCreate,
  isPending: pendingCreate,
} = useCreateFolderAnidada()
const {
  mutateAsync: mutateCompartirCarpeta,
  isSuccess: successCompartirCarpeta,
  isPending: pendingCompartirCarpeta,
} = useShareFolder()
const {
  mutateAsync: mutateCompartirArchivo,
  isSuccess: successCompartirArchivo,
  isPending: pendingCompartirArchivo,
} = useShareFile()
const {
  mutateAsync: mutateShareMultiple,
  isSuccess: successShareMultiple,
  isPending: pendingShareMultiple,
} = useShareMultiple()
const {
  mutateAsync: mutatePapeleraSelected,
  isSuccess: successPapeleraSelected,
  isPending: pendingPapeleraSelected,
} = useMoveSelectedTrash()
const { toggleFavorite, favoriteState } = useToggleFavoriteMultiple()

const pagina = ref<number>(1)
const limite = config.LIMITE_FETCH
const busqueda = ref<string>('')
const busquedaDebounced = ref<string>('')
const setBusquedaDebounced = useDebounceFn((value: string) => {
  if (busquedaDebounced.value === value) return

  busquedaDebounced.value = value
  pagina.value = 1
}, 500)

watch(busqueda, (nuevoValor: string) => {
  setBusquedaDebounced(nuevoValor)
  selectedStore.reset()
})

watch(idCarpeta, () => {
  pagina.value = 1
  busqueda.value = ''
  busquedaDebounced.value = ''
  selectedStore.reset()
})

const { data: listaItems, isLoading: loadingItems } = useGetFolderItems(
  idCarpeta,
  pagina,
  limite,
  busquedaDebounced,
)
const {
  dataItems: itemsOptimistas,
  arrastrado,
  permitirSoltar,
  soltarEnDestino,
  destinoActivo,
  cursor,
  salirDelDestino,
  puedeArrastrar,
  iniciarArrastre,
  terminarArrastre,
  sobreCarpeta,
  soltarEnCarpeta,
} = useArrastrarItem(listaItems)
const dataItems = computed(() => {
  if (route.name === 'carpeta') {
    return itemsOptimistas.value
  }

  return listaItems.value
})

const carpetaSuperior = computed(() => {
  const indice = folderStore.carpetaActiva.findIndex((carpeta) => carpeta.id === idCarpeta.value)

  if (indice > 0) {
    return folderStore.carpetaActiva[indice - 1]
  }

  return undefined
})

const subirAbierto = ref<boolean>(false)
const crearAbierto = ref<boolean>(false)
const compartirCarpetaAbierto = ref<boolean>(false)
const compartirMultipleAbierto = ref<boolean>(false)
const idCarpetaSeleccionada = ref<string | null>(null)
const compartirArchivoAbierto = ref<boolean>(false)
const idArchivoSeleccionado = ref<string | null>(null)

async function descargarArchivo(id: string, nombre: string) {
  await downloadFileService(id, nombre)
}

function subirArchivo(formData: FormData) {
  return mutacionSubir.mutateAsync({
    idCarpeta: idCarpeta.value,
    data: formData,
  })
}

async function crearCarpeta(nombreCarpeta: string) {
  try {
    await mutateCreate({ idCarpetaPadre: idCarpeta.value, nombreCarpeta: nombreCarpeta })
  } catch {}

  if (successCreate.value) crearAbierto.value = false
}

function handleNavigationDetallesCarpeta(idCarpeta: string, nombreCarpeta: string) {
  folderStore.setCarpetaActiva(idCarpeta, nombreCarpeta)

  if (route.name === 'favoritos' || route.name === 'carpetaFavorita') {
    router.push({ name: 'carpetaFavorita', params: { id: idCarpeta } })
  } else {
    router.push({ name: 'carpeta', params: { id: idCarpeta } })
  }
}

async function compartirCarpeta(correo: string) {
  try {
    if (idCarpetaSeleccionada.value) {
      await mutateCompartirCarpeta({
        id_carpeta: idCarpetaSeleccionada.value,
        correo_usuario: correo,
      })

      if (successCompartirCarpeta.value) compartirCarpetaAbierto.value = false
    } else {
      toast.error('Error al seleccionar la carpeta a compartir')
    }
  } catch {}
}

function abrirCompartirCarpeta(idCarpeta: string) {
  compartirCarpetaAbierto.value = true
  idCarpetaSeleccionada.value = idCarpeta
}

async function compartirArchivo(correo: string) {
  try {
    if (idArchivoSeleccionado.value) {
      await mutateCompartirArchivo({
        id_archivo: idArchivoSeleccionado.value,
        correo_usuario: correo,
      })

      if (successCompartirArchivo.value) compartirArchivoAbierto.value = false
    } else {
      toast.error('Error al seleccionar el archivo a compartir')
    }
  } catch {}
}

function abrirCompartirArchivo(idArchivo: string) {
  compartirArchivoAbierto.value = true
  idArchivoSeleccionado.value = idArchivo
}

async function descargarCarpeta(id: string, nombre: string) {
  await downloadFolderService(id, nombre)
}

async function compartirSeleccion(correo: string) {
  try {
    if (selectedStore.hayItems) {
      const data = {
        correo_usuario: correo,
        items: selectedStore.itemsSeleccionados,
      }

      await mutateShareMultiple(data)

      if (successShareMultiple.value) {
        selectedStore.reset()
        compartirMultipleAbierto.value = false
      }
    } else {
      toast.error('Selecciona items')
    }
  } catch {}
}

function handleSelection(id: string, tipo: 'file' | 'folder') {
  selectedStore.toggleSeleccionado(id, tipo)
}

function handleSelectAll(checked: boolean | 'indeterminate') {
  if (checked && dataItems.value?.items) {
    const items = dataItems.value.items

    const arr = items?.map((i) => {
      return {
        id: i.id,
        tipo: (i.tipo === 'file' ? 'archivo' : 'carpeta') as 'archivo' | 'carpeta',
      }
    })

    selectedStore.seleccionarTodos(arr)
  } else {
    selectedStore.reset()
  }
}

async function descargarSeleccion() {
  try {
    if (selectedStore.hayItems) {
      await downloadMultipleService(selectedStore.itemsSeleccionados)
    } else {
      toast.error('Selecciona items')
    }
  } catch {
  } finally {
    selectedStore.reset()
  }
}

async function mandarPapeleraSeleccion() {
  try {
    if (selectedStore.hayItems) {
      await mutatePapeleraSelected(selectedStore.itemsSeleccionados)

      if (successPapeleraSelected.value) selectedStore.reset()
    } else {
      toast.error('Selecciona items')
    }
  } catch {}
}

async function mandarItemPapelera(idItem: string, tipo: 'file' | 'folder') {
  try {
    const data: ItemMultipleRequest = [
      {
        id: idItem,
        tipo: tipo === 'file' ? 'archivo' : 'carpeta',
      },
    ]

    await mutatePapeleraSelected(data)
  } catch {}
}
</script>

<template>
  <div class="space-y-2">
    <div class="flex flex-col gap-4 flex-wrap justify-between sm:flex-row">
      <div class="flex items-center gap-4">
        <DropdownMenu>
          <DropdownMenuTrigger as-child>
            <Button variant="outline" class="hover:cursor-pointer">
              <Plus />
              Añadir
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent class="w-56" align="start">
            <DropdownMenuLabel>Archivos</DropdownMenuLabel>
            <DropdownMenuGroup>
              <DropdownMenuItem class="hover:cursor-pointer" @click="subirAbierto = true">
                <Upload />
                Subir archivos
              </DropdownMenuItem>
            </DropdownMenuGroup>
            <DropdownMenuSeparator />
            <DropdownMenuLabel>Organización</DropdownMenuLabel>
            <DropdownMenuGroup>
              <DropdownMenuItem class="hover:cursor-pointer" @click="crearAbierto = true">
                <FolderPlus />
                Crear carpeta
              </DropdownMenuItem>
            </DropdownMenuGroup>
          </DropdownMenuContent>
        </DropdownMenu>

        <InputGroup>
          <InputGroupInput placeholder="Buscar..." v-model="busqueda" id="busqueda" />
          <InputGroupAddon>
            <SearchIcon />
          </InputGroupAddon>
          <InputGroupAddon align="inline-end">
            <Spinner v-if="loadingItems" />
            <span v-else>
              {{ dataItems?.total ?? 0 }}
              {{ (dataItems?.total ?? 0) === 1 ? 'resultado' : 'resultados' }}</span
            >
          </InputGroupAddon>
        </InputGroup>
      </div>

      <div class="flex items-center gap-4" v-if="selectedStore.hayItems">
        <Button variant="outline" class="cursor-pointer" @click="compartirMultipleAbierto = true">
          <Share2 />
          Compartir
        </Button>

        <Button
          variant="outline"
          class="cursor-pointer"
          @click="descargarSeleccion"
          :disabled="downloadStore.descargandoMultiple"
        >
          <Spinner v-if="downloadStore.descargandoMultiple" />
          <Download v-else />
          {{ downloadStore.descargandoMultiple ? 'Descargando...' : 'Descargar' }}
        </Button>

        <Button
          class="hover:cursor-pointer bg-red-600 hover:bg-red-700"
          @click="mandarPapeleraSeleccion"
          :disabled="pendingPapeleraSelected"
        >
          <Spinner v-if="pendingPapeleraSelected" />
          <Trash2 v-else />
          {{ pendingPapeleraSelected ? 'Eliminando...' : 'Eliminar' }}
        </Button>
      </div>
    </div>

    <ArchivoDialog v-model:open="subirAbierto" :subir="subirArchivo" />
    <CompartirArchivoDialog
      v-model:open="compartirArchivoAbierto"
      :pending="pendingCompartirArchivo"
      :reset="compartirArchivoAbierto"
      @compartir-archivo="compartirArchivo"
    />
    <CrearCarpetaDialog
      v-model:open="crearAbierto"
      @crear-carpeta="crearCarpeta"
      :pending="pendingCreate"
      :reset="crearAbierto"
    />
    <CompartirCarpetaDialog
      v-model:open="compartirCarpetaAbierto"
      :pending="pendingCompartirCarpeta"
      :reset="compartirCarpetaAbierto"
      @compartir-carpeta="compartirCarpeta"
    />
    <CompartirMultipleDialog
      v-model:open="compartirMultipleAbierto"
      :pending="pendingShareMultiple"
      :reset="compartirMultipleAbierto"
      @compartir-seleccionado="compartirSeleccion"
    />

    <div v-if="route.name === 'carpeta' && arrastrado" class="flex flex-wrap gap-2">
      <div
        v-if="carpetaSuperior"
        class="rounded-md border border-dashed px-3 py-2 text-sm"
        :class="{ 'bg-sky-100 dark:bg-sky-950': destinoActivo === carpetaSuperior.id }"
        @dragover="permitirSoltar($event, carpetaSuperior.id)"
        @dragleave="salirDelDestino($event, carpetaSuperior.id)"
        @drop="soltarEnDestino($event, carpetaSuperior.id)"
      >
        Soltar en {{ carpetaSuperior.nombre }}
      </div>
      <div
        class="rounded-md border border-dashed px-3 py-2 text-sm"
        :class="{ 'bg-sky-100 dark:bg-sky-950': destinoActivo === null }"
        @dragover="permitirSoltar($event, null)"
        @dragleave="salirDelDestino($event, null)"
        @drop="soltarEnDestino($event, null)"
      >
        Soltar en la raíz de Almacenamiento
      </div>
    </div>

    <Teleport to="body">
      <span
        aria-hidden="true"
        class="pointer-events-none fixed z-50 -mt-3 -translate-x-1/2 -translate-y-full rounded-full bg-black px-3 py-1 text-xs font-medium whitespace-nowrap text-white shadow-sm transition-[opacity,visibility] duration-150 ease-out motion-reduce:transition-none"
        :class="
          route.name === 'carpeta' && destinoActivo !== undefined
            ? 'visible opacity-100'
            : 'invisible opacity-0'
        "
        :style="{ left: cursor.x + 'px', top: cursor.y + 'px' }"
      >
        Suelta aquí para mover
      </span>
    </Teleport>

    <Table>
      <TableCaption v-if="loadingItems || noData">
        {{ loadingItems ? 'Cargando...' : 'Esta carpeta no tiene contenido.' }}
      </TableCaption>

      <TableHeader class="bg-neutral-100">
        <TableRow>
          <TableHead>
            <Checkbox
              class="border-neutral-400"
              :model-value="todosSeleccionados"
              @update:model-value="handleSelectAll"
              v-if="dataItems && dataItems.total > 0"
            />
          </TableHead>
          <TableHead>Nombre</TableHead>
          <TableHead>Propietario</TableHead>
          <TableHead>Tamaño</TableHead>
          <TableHead>Fecha Subida</TableHead>
          <TableHead>Acciones</TableHead>
        </TableRow>
      </TableHeader>

      <TableBody v-if="!noData">
        <TableRow
          v-for="item in dataItems?.items"
          :key="item.id"
          @click="
            item.tipo === 'folder'
              ? handleNavigationDetallesCarpeta(item.id, item.nombre_original)
              : null
          "
          :class="{
            'hover:cursor-pointer': item.tipo === 'folder',
            'bg-sky-100 hover:bg-sky-100 dark:bg-sky-950 dark:hover:bg-sky-950':
              route.name === 'carpeta' && destinoActivo === item.id,
          }"
          @dragover="route.name === 'carpeta' && sobreCarpeta($event, item)"
          @dragleave="route.name === 'carpeta' && salirDelDestino($event, item.id)"
          @drop="route.name === 'carpeta' && soltarEnCarpeta($event, item)"
        >
          <TableCell class="cursor-default" @click.stop>
            <div class="flex items-center gap-4">
              <span
                v-if="route.name === 'carpeta' && puedeArrastrar(item)"
                class="group/arrastre relative inline-flex text-muted-foreground"
                @click.stop
              >
                <span
                  class="inline-flex cursor-grab active:cursor-grabbing"
                  draggable="true"
                  @dragstart="iniciarArrastre($event, item)"
                  @dragend="terminarArrastre"
                >
                  <GripVertical :size="18" />
                </span>
                <span
                  class="pointer-events-none absolute top-1/2 left-full z-10 ml-2 hidden -translate-y-1/2 rounded bg-popover px-2 py-1 text-xs whitespace-nowrap text-popover-foreground shadow-sm group-hover/arrastre:block"
                >
                  Arrastra para mover
                </span>
              </span>
              <Checkbox
                class="border-neutral-400"
                :model-value="selectedStore.estaSeleccionado(item.id)"
                @update:model-value="() => handleSelection(item.id, item.tipo)"
              />

              <Star
                @click.stop="toggleFavorite(item)"
                :size="20"
                :fill="favoriteState(item) ? 'black' : 'transparent'"
              />
            </div>
          </TableCell>

          <TableCell class="font-medium">
            <div class="flex items-center gap-2">
              <Folder :size="20" v-if="item.tipo === 'folder'" />
              <component :is="getIconExtension(item.nombre_original)" :size="20" v-else />
              {{ item.nombre_original }}
            </div>
          </TableCell>
          <TableCell class="font-medium">
            {{ item.nombre_usuario }}
          </TableCell>
          <TableCell class="font-medium">
            {{ item.tipo === 'file' ? formatearTamañoService(item.tamaño_bytes) : '-' }}
          </TableCell>
          <TableCell class="font-medium">
            {{ formatDateService(item.fecha_creacion) }}
          </TableCell>
          <TableCell>
            <DropdownMenu>
              <DropdownMenuTrigger as-child>
                <Button variant="outline" size="icon" class="hover:cursor-pointer" @click.stop>
                  <Ellipsis />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent>
                <DropdownMenuLabel>Acciones</DropdownMenuLabel>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  class="hover:cursor-pointer"
                  @click="
                    item.tipo === 'folder'
                      ? descargarCarpeta(item.id, item.nombre_original)
                      : descargarArchivo(item.id, item.nombre_original)
                  "
                >
                  <Download />
                  Descargar
                </DropdownMenuItem>
                <DropdownMenuItem
                  v-if="esPropietario(item.id_usuario)"
                  class="hover:cursor-pointer"
                  @click="
                    item.tipo === 'folder'
                      ? abrirCompartirCarpeta(item.id)
                      : abrirCompartirArchivo(item.id)
                  "
                >
                  <Share2 />
                  Compartir
                </DropdownMenuItem>
                <DropdownMenuItem
                  v-if="esPropietario(item.id_usuario)"
                  class="hover:cursor-pointer"
                  @click="mandarItemPapelera(item.id, item.tipo)"
                >
                  <Trash2 />
                  Eliminar
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </TableCell>
        </TableRow>
      </TableBody>
    </Table>
  </div>

  <div class="flex flex-col gap-6 pt-10">
    <Pagination
      v-if="dataItems && dataItems.total > 0"
      v-slot="{ page }"
      :items-per-page="dataItems.limite"
      :total="dataItems?.total"
      v-model:page="pagina"
    >
      <PaginationContent v-slot="{ items }">
        <PaginationPrevious class="hover:cursor-pointer" />
        <PaginationFirst class="hover:cursor-pointer" />
        <template v-for="(item, index) in items" :key="index">
          <PaginationItem
            v-if="item.type === 'page'"
            :value="item.value"
            :is-active="item.value === page"
            class="hover:cursor-pointer"
          >
            {{ item.value }}
          </PaginationItem>
        </template>
        <PaginationEllipsis :index="4" />
        <PaginationLast class="hover:cursor-pointer" />
        <PaginationNext class="hover:cursor-pointer" />
      </PaginationContent>
    </Pagination>
  </div>
</template>
