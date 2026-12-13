<template>
  <section class="space-y-3">
    <h2 class="text-lg font-semibold">Responsable del tratamiento</h2>
    <p>
      Daniel Martínez Fernández es el responsable del tratamiento de los datos personales en Zetta
      Drive. Puedes escribirle a
      <a href="mailto:mfdanielmf@gmail.com" class="underline">mfdanielmf@gmail.com</a>.
    </p>
  </section>

  <section class="space-y-3">
    <h2 class="text-lg font-semibold">Qué datos tratamos y para qué</h2>
    <ul class="list-disc space-y-3 pl-5">
      <li>
        <strong>Cuenta y acceso.</strong> Pedimos un nombre de usuario, un correo electrónico y una
        contraseña para crear y proteger tu cuenta. Sin estos datos no podemos darla de alta.
        Guardamos un hash de la contraseña y usamos un token para autenticar tu sesión.
      </li>
      <li>
        <strong>Almacenamiento y uso compartido.</strong> Tratamos los archivos que subes, sus
        metadatos (como el nombre, tamaño, carpeta y fecha de creación) y las relaciones que se
        generan al marcar favoritos o compartir contenido. Estos datos permiten prestar las
        funciones que solicitas. La base jurídica para gestionar la cuenta y prestar el servicio es
        la ejecución de la relación de servicio (art. 6.1.b del RGPD).
      </li>
      <li>
        <strong>Seguridad y funcionamiento.</strong> Usamos información técnica, como la dirección
        IP y los registros de actividad técnica, para limitar peticiones abusivas, diagnosticar
        errores y proteger el servicio. La base jurídica es el interés legítimo en mantener Zetta
        seguro y operativo (art. 6.1.f del RGPD).
      </li>
    </ul>
  </section>

  <section class="space-y-3">
    <h2 class="text-lg font-semibold">Quién puede recibir los datos</h2>
    <p>
      Cuando compartes un archivo o una carpeta, los usuarios registrados que selecciones pueden
      acceder al contenido que compartes con ellos. Para operar Zetta intervienen proveedores de
      alojamiento web, API, base de datos y almacenamiento de archivos. La infraestructura de Zetta
      se configura en regiones europeas.
    </p>
    <p>
      Tu navegador solicita la fuente Inter a Google Fonts. Google recibe la dirección IP y datos
      técnicos de la solicitud para servir la fuente.
      <a
        href="https://fonts.googleblog.com/2022/11/your-privacy-and-google-fonts.html"
        class="underline"
      >
        Información de privacidad de Google Fonts </a
      >.
    </p>
  </section>

  <section class="space-y-3">
    <h2 class="text-lg font-semibold">Cuánto tiempo conservamos los datos</h2>
    <p>
      Los datos de tu cuenta se conservan mientras esté activa. Puedes solicitar su supresión por
      correo.
    </p>
    <p>
      Los archivos y las carpetas que envías a la papelera pueden restaurarse durante el periodo
      configurado para la papelera, que es de 30 días por defecto. Puedes eliminarlos
      permanentemente antes desde la papelera. Al concluir ese periodo, los elimina el proceso
      automático de limpieza.
    </p>
  </section>

  <section class="space-y-3">
    <h2 class="text-lg font-semibold">Tus derechos</h2>
    <p>
      Puedes solicitar el acceso a tus datos, su rectificación o supresión, la limitación del
      tratamiento, la portabilidad y la oposición cuando proceda. Para ejercer estos derechos,
      escribe al correo del responsable indicado arriba. También puedes presentar una reclamación
      ante la autoridad de protección de datos competente, como la
      <a href="https://www.aepd.es/derechos-y-deberes/conoce-tus-derechos" class="underline">
        Agencia Española de Protección de Datos </a
      >.
    </p>
  </section>

  <section class="space-y-3">
    <h2 class="text-lg font-semibold">Datos guardados en el navegador</h2>
    <p>
      La <RouterLink :to="{ name: 'cookies' }" class="underline">política de cookies</RouterLink>
      detalla cómo guarda Zetta la sesión y las preferencias de navegación en tu dispositivo.
    </p>
  </section>
</template>
