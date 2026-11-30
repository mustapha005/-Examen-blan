import Keycloak from 'keycloak-js';
declare global { interface Window { __SDIA_CONFIG__?: { apiUrl: string; keycloakUrl: string; realm: string; clientId: string } } }
const config = window.__SDIA_CONFIG__ ?? { apiUrl: 'http://localhost:8888', keycloakUrl: 'http://localhost:8080', realm: 'sdia', clientId: 'sdia-frontend' };
export const apiUrl = config.apiUrl;
export const auth = new Keycloak({ url: config.keycloakUrl, realm: config.realm, clientId: config.clientId });
let initialization: Promise<boolean> | undefined;
export function initializeAuth() { return initialization ??= auth.init({ pkceMethod: 'S256', checkLoginIframe: false }); }
export async function accessToken() { await auth.updateToken(30); if (!auth.token) throw new Error('Veuillez vous reconnecter.'); return auth.token; }
export async function api<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const response = await fetch(apiUrl + path, { method, signal: AbortSignal.timeout(20000), headers: { Authorization: 'Bearer ' + await accessToken(), ...(body === undefined ? {} : { 'Content-Type': 'application/json' }) }, body: body === undefined ? undefined : JSON.stringify(body) });
  if (!response.ok) { const error = await response.json().catch(() => ({})); throw new Error(error.detail ?? (response.status === 403 ? 'Vous ne disposez pas des droits nécessaires.' : 'Le service ne répond pas (' + response.status + ').')); }
  return response.json();
}
export type Customer = { id: string; name: string; address: string; email: string; phone: string };
export type Category = { id: string; name: string; description: string };
export type ProductState = 'AVAILABLE' | 'OUT_OF_STOCK' | 'IN_PRODUCTION' | 'DISCONTINUED';
export type Product = { id: string; name: string; price: number; stockQuantity: number; state: ProductState; categoryId: string };
export type OrderStatus = 'CREATED' | 'ACTIVATED' | 'ABANDONED' | 'IN_PREPARATION' | 'SHIPPED' | 'DELIVERED';
export type OrderLine = { id: string; productId: string; productName: string; quantity: number; unitPrice: number; discount: number; lineTotal: number };
export type Order = { id: string; customerId: string; orderDate: string; deliveryDate: string; deliveryAddress: string; status: OrderStatus; activationPending: boolean; activationFailure: string | null; total: number; lines: OrderLine[] };
export type WindowResult = { start: number; end: number; count: number; total: number; provisional: boolean };
export type Receipt = { id: string; message: string };
export const money = (value: number) => new Intl.NumberFormat('fr-MA', { style: 'currency', currency: 'MAD' }).format(value);
export const date = (value: string) => new Intl.DateTimeFormat('fr-MA', { dateStyle: 'medium' }).format(new Date(value));
export const time = (value: number) => new Date(value).toLocaleTimeString('fr-MA', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
export const statusLabels: Record<OrderStatus, string> = { CREATED: 'Créée', ACTIVATED: 'Activée', ABANDONED: 'Abandonnée', IN_PREPARATION: 'En préparation', SHIPPED: 'Expédiée', DELIVERED: 'Livrée' };
export const stateLabels: Record<ProductState, string> = { AVAILABLE: 'Disponible', OUT_OF_STOCK: 'Rupture', IN_PRODUCTION: 'En production', DISCONTINUED: 'Abandonné' };

