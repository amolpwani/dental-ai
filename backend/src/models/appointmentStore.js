
const store = [];

export function createAppointment(obj) {
  const appt = { id: String(Date.now()), createdAt: new Date().toISOString(), ...obj };
  store.push(appt);
  return appt;
}

export function updateAppointment(id, data) {
  const idx = store.findIndex(a => a.id === id);
  if (idx === -1) return null;
  store[idx] = { ...store[idx], ...data };
  return store[idx];
}

export function getAppointment(id) {
  return store.find(a => a.id === id);
}
