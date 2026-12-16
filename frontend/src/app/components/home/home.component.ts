import { ChangeDetectionStrategy, Component, computed, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { PublicProductsService } from '../../core/services/public-products.service';
import { ProductCardComponent } from '../../shared/product-card/product-card.component';
import { InstallationsGalleryComponent } from './installations-gallery.component';
import { ClinicContactService } from '../../core/services/clinic-contact.service';

@Component({
  selector: 'app-home',
  standalone: true,
  imports: [RouterLink, ProductCardComponent, InstallationsGalleryComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  styleUrl: './home.component.css',
  template: `
    <section class="home-hero" aria-labelledby="home-title">
      <div class="hero-layout mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div class="hero-copy">
          <p class="hero-eyebrow"><span aria-hidden="true"></span> Atención veterinaria en Ayacucho</p>
          <h1 id="home-title">Su bienestar,<br />nuestra <span>prioridad.</span></h1>
          <p class="hero-clinic">Clínica Veterinaria San Martín de Porres</p>
          <p class="hero-description">Cuidado, amor y salud para tus mejores amigos. Acompañamos a tu mascota en cada etapa de su vida con atención cercana y profesional.</p>
          <div class="hero-actions">
            <a routerLink="/reservar-cita" class="site-button">Reservar una cita <span aria-hidden="true">↗</span></a>
            <a routerLink="/servicios" class="site-button site-button-secondary">Conocer servicios</a>
          </div>
          <p class="hero-location"><span aria-hidden="true">📍</span> Jr. Quinua N° 178 · Cercado, Ayacucho</p>
        </div>
        <div class="hero-visual">
          <img src="https://images.unsplash.com/photo-1518717758536-85ae29035b6d?auto=format&fit=crop&w=1000&q=85" alt="Perro disfrutando de un momento de descanso" width="1000" height="1000" fetchpriority="high" class="hero-image" />
          <div class="hero-note"><span class="hero-note-icon" aria-hidden="true">♥</span><div><strong>Un cuidado que se siente</strong><span>Para ti, familia. Para nosotros, también.</span></div></div>
        </div>
      </div>
    </section>

    <nav class="home-shortcuts mx-auto max-w-7xl px-4 sm:px-6 lg:px-8" aria-label="Accesos rápidos">
      <a routerLink="/servicios"><span class="shortcut-icon" aria-hidden="true">✚</span><span><strong>Servicios veterinarios</strong><small>Conoce cómo podemos ayudarte</small></span><span aria-hidden="true">↗</span></a>
      <a routerLink="/productos"><span class="shortcut-icon" aria-hidden="true">♧</span><span><strong>Tienda para mascotas</strong><small>Todo para su día a día</small></span><span aria-hidden="true">↗</span></a>
      <a [href]="contact.telUrl()"><span class="shortcut-icon" aria-hidden="true">☎</span><span><strong>Hablemos de tu mascota</strong><small>{{ contact.displayPhone() }}</small></span><span aria-hidden="true">↗</span></a>
    </nav>

    <section class="bg-brand-50 py-14 sm:py-20 lg:py-24" aria-labelledby="about-title">
      <div class="mx-auto grid max-w-7xl items-center gap-10 px-4 sm:px-6 lg:grid-cols-[1.02fr_.98fr] lg:gap-16 lg:px-8">
        <div class="lg:order-1">
          <div class="mb-5 flex items-center gap-3">
            <span class="grid h-10 w-10 place-items-center rounded-full bg-brand-100 text-brand-600" aria-hidden="true">
              <svg class="h-6 w-6" viewBox="0 0 24 24" fill="currentColor"><circle cx="6" cy="8" r="2"/><circle cx="10" cy="5" r="2"/><circle cx="14" cy="5" r="2"/><circle cx="18" cy="8" r="2"/><path d="M12 10c-3.5 0-6 2.5-6 5.4C6 18.3 8.6 20 12 20s6-1.7 6-4.6c0-2.9-2.5-5.4-6-5.4Z"/></svg>
            </span>
            <p class="text-sm font-extrabold uppercase tracking-[0.2em] text-brand-600">Nosotros</p>
          </div>
          <h2 id="about-title" class="max-w-xl text-3xl font-black leading-tight tracking-tight text-pet-900 sm:text-4xl lg:text-5xl">Cuidamos la salud de quienes más amas</h2>
          <p class="mt-5 max-w-xl text-base leading-7 text-slate-600 sm:text-lg sm:leading-8">En la Clínica Veterinaria San Martín de Porres acompañamos a tu mascota con atención cercana, experiencia y un cuidado responsable en cada etapa de su vida.</p>
          <p class="mt-4 max-w-xl text-sm leading-7 text-slate-500 sm:text-base">Nuestro equipo trabaja para que cada visita sea tranquila y para que encuentres orientación, servicios y productos pensados para su bienestar.</p>

          <div class="mt-8 flex flex-wrap gap-3">
            <a routerLink="/servicios" class="site-button">Explorar servicios <span aria-hidden="true">→</span></a>
            <a routerLink="/productos" class="site-button site-button-secondary">Ver productos</a>
          </div>
        </div>

        <div class="lg:order-2 px-3 sm:px-0">
          <div class="relative mx-auto max-w-xl">
             <div class="absolute -inset-2 translate-x-2 translate-y-2 rounded-[1.5rem] bg-brand-500 sm:-inset-3"></div>
             <div class="relative overflow-hidden rounded-[1.4rem] border-4 border-white bg-brand-500 shadow-xl shadow-brand-500/15">
               <img src="https://images.unsplash.com/photo-1518717758536-85ae29035b6d?auto=format&fit=crop&w=1200&q=88" alt="Perro descansando" loading="lazy" class="h-[280px] w-full object-cover object-center sm:h-[390px] lg:h-[440px]" />
            </div>
            <span class="absolute -bottom-4 -left-3 grid h-16 w-16 place-items-center rounded-2xl bg-pet-900 text-brand-200 shadow-lg sm:h-20 sm:w-20" aria-hidden="true"><svg class="h-9 w-9 sm:h-11 sm:w-11" viewBox="0 0 24 24" fill="currentColor"><circle cx="6" cy="8" r="2"/><circle cx="10" cy="5" r="2"/><circle cx="14" cy="5" r="2"/><circle cx="18" cy="8" r="2"/><path d="M12 10c-3.5 0-6 2.5-6 5.4C6 18.3 8.6 20 12 20s6-1.7 6-4.6c0-2.9-2.5-5.4-6-5.4Z"/></svg></span>
          </div>
        </div>
      </div>
    </section>

    <div class="max-w-7xl mx-auto px-4 py-12 sm:px-6 lg:px-8 lg:py-16">
       <h2 class="text-2xl font-extrabold text-pet-900 text-center mb-6">El bienestar de las mascotas nos inspira</h2>
      <div class="grid grid-cols-2 md:grid-cols-4 gap-3 sm:gap-4 mb-12">
        <img src="https://images.unsplash.com/photo-1583511655857-d19b40a7a54e?auto=format&fit=crop&w=400&q=80" class="h-48 w-full object-cover rounded-2xl shadow" alt="perrito" />
        <img src="https://images.unsplash.com/photo-1592194996308-7b43878e84a6?auto=format&fit=crop&w=400&q=80" class="h-48 w-full object-cover rounded-2xl shadow" alt="gatito" />
        <img src="https://images.unsplash.com/photo-1601758228041-f3b2795255f1?auto=format&fit=crop&w=400&q=80" class="h-48 w-full object-cover rounded-2xl shadow" alt="perro familia" />
        <img src="https://images.unsplash.com/photo-1558788353-f76d92427f16?auto=format&fit=crop&w=400&q=80" class="h-48 w-full object-cover rounded-2xl shadow" alt="perro feliz" />
      </div>

      <div class="home-service-cards grid md:grid-cols-3 gap-6 text-left">
        <div class="site-card flex flex-col p-5 sm:p-6">
          <img src="https://images.unsplash.com/photo-1576201836106-db1758fd1c97?auto=format&fit=crop&w=600&q=80" class="h-36 w-full object-cover rounded-xl mb-4" alt="consulta" />
          <h3 class="font-bold text-pet-900 mb-1">Consulta Médica - S/ 50</h3>
          <p class="text-sm text-gray-600">Atención integral para perros, gatos y más.</p>
           <a routerLink="/servicios" class="site-button mt-auto w-full">Ver servicio</a>
        </div>
        <div class="site-card flex flex-col p-5 sm:p-6">
          <img src="https://images.unsplash.com/photo-1516734212186-a967f81ad0d7?auto=format&fit=crop&w=600&q=80" class="h-36 w-full object-cover rounded-xl mb-4" alt="grooming" />
          <h3 class="font-bold text-pet-900 mb-1">Grooming y Baño - S/ 60</h3>
          <p class="text-sm text-gray-600">Belleza y higiene con amor.</p>
           <a routerLink="/servicios" class="site-button mt-auto w-full">Ver servicio</a>
        </div>
        <div class="site-card flex flex-col p-5 sm:p-6">
          <img src="https://images.unsplash.com/photo-1629909613654-28e377c37b09?auto=format&fit=crop&w=600&q=80" class="h-36 w-full object-cover rounded-xl mb-4" alt="vacunas" />
          <h3 class="font-bold text-pet-900 mb-1">Vacunas - S/ 45</h3>
          <p class="text-sm text-gray-600">Prevención y cuidado seguro.</p>
           <a routerLink="/servicios" class="site-button mt-auto w-full">Ver servicio</a>
        </div>
      </div>
      <div class="mt-8 text-center">
        <a routerLink="/servicios" class="site-button px-7">
          Conocer todos los servicios
          <svg class="h-4 w-4" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 10h12m-5-5 5 5-5 5"/></svg>
        </a>
      </div>
    </div>

    <app-installations-gallery />

    <section class="bg-brand-50 py-16">
      <div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div class="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
           <div><p class="text-sm font-bold uppercase tracking-[0.18em] text-brand-600">Tienda para mascotas</p><h2 class="mt-2 text-3xl font-extrabold text-pet-900 sm:text-4xl">Productos destacados</h2><p class="mt-3 text-slate-600">Encuentra lo mejor para el cuidado y felicidad de tu mascota.</p></div>
           <a routerLink="/productos" class="inline-flex min-h-11 items-center font-bold text-brand-600 hover:text-brand-700">Ver todo el catálogo →</a>
        </div>
         @if (catalog.loading() && catalog.products().length === 0) {
           <div class="mt-9 grid gap-6 lg:grid-cols-[250px_1fr]" aria-live="polite" aria-label="Cargando productos destacados">
             <div class="min-h-44 animate-pulse rounded-3xl bg-slate-200"></div>
             <div class="grid gap-6 sm:grid-cols-2 xl:grid-cols-3">
               @for (placeholder of [1, 2, 3]; track placeholder) { <div class="min-h-80 animate-pulse rounded-3xl bg-slate-200"></div> }
             </div>
           </div>
         } @else if (catalog.error()) {
           <div class="mt-9 rounded-3xl border border-rose-200 bg-rose-50 px-6 py-10 text-center" role="alert">
             <p class="font-bold text-rose-900">No pudimos cargar los productos destacados.</p>
             <p class="mt-2 text-sm text-rose-800">Puedes reintentarlo sin salir de esta página.</p>
             <button type="button" (click)="catalog.load()" class="site-button mt-5">Reintentar</button>
           </div>
         } @else if (featuredProducts().length > 0) {
           <div class="mt-9 grid gap-6 lg:grid-cols-[250px_1fr]">
           <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-1">
             <a routerLink="/productos" class="relative min-h-44 overflow-hidden rounded-3xl bg-pet-900 p-6 text-white"><div class="absolute -bottom-10 -right-8 h-32 w-32 rounded-full bg-brand-500/30"></div><p class="text-xs font-bold uppercase tracking-wider text-brand-200">Selección del mes</p><h3 class="mt-3 text-2xl font-black">Ofertas especiales</h3><span class="mt-5 inline-block text-sm font-bold">Descubrir productos →</span></a>
             <a routerLink="/productos" class="relative min-h-44 overflow-hidden rounded-2xl bg-brand-100 p-6 text-pet-900 transition hover:bg-brand-200"><div class="absolute -right-6 -top-8 h-28 w-28 rounded-full bg-brand-500/15"></div><p class="text-xs font-bold uppercase tracking-wider text-brand-700">Recién llegados</p><h3 class="mt-3 text-2xl font-extrabold">Nuevos productos</h3><span class="mt-5 inline-block text-sm font-bold">Ver novedades →</span></a>
            </div>
            <div class="grid gap-6 sm:grid-cols-2 xl:grid-cols-3">@for (product of featuredProducts(); track product.id) { <app-product-card [item]="product" /> }</div>
           </div>
         } @else {
           <div class="mt-9 rounded-3xl border border-dashed border-slate-300 bg-white px-6 py-10 text-center">
             <p class="font-bold text-pet-900">Próximamente tendremos productos destacados.</p>
             <a routerLink="/productos" class="site-button mt-5">Ver catálogo</a>
           </div>
         }
      </div>
    </section>

    <section class="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
      <div class="text-center"><h2 class="text-3xl font-black text-pet-900">Categorías favoritas</h2><p class="mt-3 text-slate-600">Todo lo que tu compañero necesita, en un solo lugar.</p></div>
      <div class="mt-9 grid gap-6 md:grid-cols-3">
        @for (category of favoriteCategories; track category.title) {
          <article class="group relative min-h-72 overflow-hidden rounded-3xl"><img [src]="category.image" [alt]="category.alt" loading="lazy" class="absolute inset-0 h-full w-full object-cover transition duration-500 group-hover:scale-105" /><div class="absolute inset-0 bg-gradient-to-t from-pet-900/95 via-pet-900/45 to-transparent"></div><div class="absolute inset-x-0 bottom-0 p-6 text-white"><h3 class="text-2xl font-black">{{ category.title }}</h3><p class="mt-2 text-sm text-brand-50">{{ category.text }}</p><a routerLink="/productos" [queryParams]="{ categoria: category.filter }" class="mt-5 inline-flex rounded-full bg-white px-4 py-2 text-sm font-bold text-brand-700">Ver productos</a></div></article>
        }
      </div>
    </section>
  `,
})
export class HomeComponent {
  readonly contact = inject(ClinicContactService);
  readonly catalog = inject(PublicProductsService);
  readonly featuredProducts = computed(() => this.catalog.products().filter((product) => product.stock > 0).slice(0, 3));
  constructor() { this.catalog.load(); }
  readonly favoriteCategories = [
    { title: 'Alimentos para mascotas', text: 'Opciones para acompañar su nutrición diaria.', filter: 'Alimentos', image: 'https://images.unsplash.com/photo-1589924691995-400dc9ecc119?auto=format&fit=crop&w=900&q=85', alt: 'Alimentos para mascotas' },
    { title: 'Accesorios para paseo', text: 'Paseos cómodos, seguros y llenos de aventura.', filter: 'Accesorios', image: 'https://images.unsplash.com/photo-1601758124510-52d02ddb7cbd?auto=format&fit=crop&w=900&q=85', alt: 'Perro disfrutando un paseo' },
    { title: 'Descanso y comodidad', text: 'Espacios suaves para recuperar energía.', filter: 'Descanso y dormitorio', image: 'https://images.unsplash.com/photo-1591946614720-90a587da4a36?auto=format&fit=crop&w=900&q=85', alt: 'Mascota descansando cómodamente' },
  ];

}
