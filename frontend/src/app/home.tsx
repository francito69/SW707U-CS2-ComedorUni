import { Ionicons, MaterialCommunityIcons } from "@expo/vector-icons";
import * as SecureStore from "expo-secure-store";
import { LinearGradient } from "expo-linear-gradient";
import { router } from "expo-router";
import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  ActivityIndicator,
  Alert,
  Pressable,
  RefreshControl,
  ScrollView,
  StatusBar,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Colors } from "../constants/theme";
import { useUser } from "../constants/UserContext";

import { API_URL, WS_URL, NGROK_HEADERS } from "../constants/api";

const ACTIVE_SERVICE_RECONNECT_MS = 5_000;

const MEAL_ICONS: Record<string, keyof typeof MaterialCommunityIcons.glyphMap> = {
  DESAYUNO: "coffee-outline",
  ALMUERZO: "silverware-fork-knife",
  CENA: "weather-night",
};

interface Plato { id: number; nombre: string; }
interface Comida {
  id: number; tipo_comida: string;
  energia_kcal: number | null; lipidos_g: number | null;
  proteinas_g: number | null; carbohidratos_g: number | null;
  platos: Plato[];
}
interface MenuDia { fecha: string; comidas: Comida[]; }

export default function HomeScreen() {
  const { user, setUser, setQueue } = useUser();
  const [menu, setMenu] = useState<MenuDia | null>(null);
  const [menuLoading, setMenuLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [joiningQueue, setJoiningQueue] = useState(false);
  const [expandedMeal, setExpandedMeal] = useState<string | null>("ALMUERZO");
  const [activeService, setActiveService] = useState<{ tipo: string } | null>(null);

  const activeServiceWs = useRef<WebSocket | null>(null);
  const activeServiceReconnect = useRef<ReturnType<typeof setTimeout> | null>(null);

  const syncQueue = useCallback(async () => {
    if (!user?.sid) return;
    try {
      const res = await fetch(`${API_URL}/queue/status?sid=${user.sid}`, { headers: NGROK_HEADERS });
      if (res.ok) {
        const data = await res.json();
        setQueue({
          numero_turno: data.numero_turno,
          tipo: data.tipo,
          posicion: data.posicion,
          estado: data.estado,
          turno_asignado: data.turno_asignado ?? undefined,
        });
      } else {
        setQueue(null);
      }
    } catch {
      // mantiene el estado previo si hay corte momentáneo de red
    }
  }, [user?.sid, setQueue]);

  const fetchMenu = useCallback(async () => {
    try {
      const res = await fetch(`${API_URL}/menu`, { headers: NGROK_HEADERS });
      if (res.ok) {
        const data = await res.json();
        setMenu(data);
      }
    } catch {
      // sin menú disponible
    } finally {
      setMenuLoading(false);
    }
  }, []);

  const applyActiveServicePayload = (data: any) => {
    if (data?.activo && data.turnos?.length) setActiveService({ tipo: data.turnos[0].tipo });
    else setActiveService(null);
  };

  const connectActiveServiceWS = useCallback(() => {
    const socket = new WebSocket(`${WS_URL}/queue/ws/active-service`);
    activeServiceWs.current = socket;

    socket.onmessage = (e) => {
      try {
        applyActiveServicePayload(JSON.parse(e.data));
      } catch {}
    };

    // Se abre/cierra el almuerzo o la cena sin que el usuario reingrese a la
    // pantalla: el backend hace broadcast por este socket cada vez que cambia
    // (ver active_service_worker en src/modules/queues/worker.py).
    socket.onclose = () => {
      activeServiceReconnect.current = setTimeout(connectActiveServiceWS, ACTIVE_SERVICE_RECONNECT_MS);
    };

    socket.onerror = () => socket.close();
  }, []);

  useEffect(() => {
    fetchMenu();
    connectActiveServiceWS();
    syncQueue();
    return () => {
      activeServiceReconnect.current && clearTimeout(activeServiceReconnect.current);
      activeServiceWs.current?.close();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleRefresh = async () => {
    setRefreshing(true);
    await Promise.all([fetchMenu(), syncQueue()]);
    setRefreshing(false);
  };

  const handleJoinQueue = async () => {
    if (!user) return;
    if (!activeService?.tipo) {
      Alert.alert("Cola", "No hay un turno activo en este horario");
      return;
    }
    setJoiningQueue(true);
    try {
      const res = await fetch(`${API_URL}/queue/join`, {
        method: "POST",
        headers: NGROK_HEADERS,
        body: JSON.stringify({ sid: user.sid, tipo: activeService.tipo }),
      });
      const data = await res.json();
      if (res.ok) {
        setQueue({
          numero_turno: data.numero_turno,
          tipo: data.tipo,
          posicion: data.posicion,
          estado: "ESPERANDO",
          raciones_restantes: data.raciones_restantes,
        });
        router.push("/ticket");
      } else {
        Alert.alert("Cola", data.detail || "No se pudo unirse a la cola");
      }
    } catch {
      Alert.alert("Error", "No se pudo conectar al servidor");
    } finally {
      setJoiningQueue(false);
    }
  };

  const handleViewTicket = () => router.push("/ticket");

  const handleLogout = async () => {
    if (!user) return;
    try {
      await fetch(`${API_URL}/logout`, {
        method: "POST",
        headers: NGROK_HEADERS,
        body: JSON.stringify({ sid: user.sid }),
      });
    } catch {}
    await SecureStore.deleteItemAsync("sid");
    setUser(null);
    router.replace("/");
  };

  const primerNombre = user?.nombre.split(" ")[0] ?? "Estudiante";
  const hasActiveService = Boolean(activeService?.tipo);

  return (
    <SafeAreaView style={styles.safeArea}>
      <StatusBar barStyle="light-content" backgroundColor={Colors.light.maroon} />
      <ScrollView
        showsVerticalScrollIndicator={false}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={handleRefresh}
            tintColor={Colors.light.maroon}
            colors={[Colors.light.maroon]}
          />
        }
      >
        {/* Header institucional */}
        <LinearGradient
          colors={[Colors.light.maroon, Colors.light.maroonLight]}
          style={styles.header}
        >
          <View style={styles.headerInfo}>
            <Text style={styles.headerEyebrow}>COMEDOR UNIVERSITARIO · UNI</Text>
            <Text style={styles.greeting}>Hola, {primerNombre}</Text>
            <Text style={styles.codigo}>Código {user?.codigo ?? "—"}</Text>
          </View>
          <Pressable
            onPress={handleLogout}
            hitSlop={{ top: 10, bottom: 10, left: 10, right: 10 }}
            accessibilityRole="button"
            accessibilityLabel="Cerrar sesión"
            style={({ pressed }) => [styles.logoutBtn, pressed && styles.pressedState]}
          >
            <MaterialCommunityIcons name="logout" size={20} color={Colors.light.white} />
          </Pressable>
        </LinearGradient>

        {/* Resumen rápido: Créditos + Estado del servicio */}
        <View style={styles.summaryRow}>
          <View style={styles.creditsCard}>
            <View style={styles.iconBadge}>
              <MaterialCommunityIcons name="school-outline" size={24} color={Colors.light.maroon} />
            </View>
            <View style={styles.creditsTextWrap}>
              <Text style={styles.creditsLabel}>CRÉDITOS LLEVADOS</Text>
              <Text style={styles.creditsValue}>{user?.creditos_llevados ?? "—"}</Text>
            </View>
            <View
              style={[
                styles.servicePill,
                hasActiveService ? styles.servicePillActive : styles.servicePillIdle,
              ]}
            >
              <View
                style={[
                  styles.serviceDot,
                  { backgroundColor: hasActiveService ? Colors.light.success : Colors.light.gray },
                ]}
              />
              <Text
                style={[
                  styles.servicePillText,
                  { color: hasActiveService ? Colors.light.success : Colors.light.gray },
                ]}
              >
                {hasActiveService ? activeService?.tipo : "CERRADO"}
              </Text>
            </View>
          </View>
        </View>

        {/* Acción principal de cola */}
        <View style={styles.queueSection}>
          {user?.queue?.estado === "ATENDIDO" ? (
            <Pressable
              style={({ pressed }) => [
                styles.joinBtn,
                { backgroundColor: Colors.light.success },
                pressed && styles.pressedState,
              ]}
              onPress={handleViewTicket}
              accessibilityRole="button"
              accessibilityLabel={`Ver ticket atendido de ${user.queue.tipo}`}
            >
              <MaterialCommunityIcons name="check-circle-outline" size={22} color={Colors.light.white} />
              <Text style={styles.queueBtnText}>
                Atendido ({user.queue.tipo}) · Turno #{user.queue.turno_asignado ?? "—"}
              </Text>
            </Pressable>
          ) : user?.queue ? (
            <Pressable
              style={({ pressed }) => [styles.viewTicketBtn, pressed && styles.pressedState]}
              onPress={handleViewTicket}
              accessibilityRole="button"
              accessibilityLabel={`Ver tu ticket en cola, posición ${user.queue.numero_turno}`}
            >
              <MaterialCommunityIcons name="ticket-confirmation-outline" size={22} color={Colors.light.white} />
              <Text style={styles.queueBtnText}>
                Ver ticket · Posición #{user.queue.numero_turno}
              </Text>
            </Pressable>
          ) : (
            <Pressable
              style={({ pressed }) => [
                styles.joinBtn,
                (!hasActiveService || joiningQueue) && styles.joinBtnDisabled,
                pressed && hasActiveService && !joiningQueue && styles.pressedState,
              ]}
              onPress={handleJoinQueue}
              disabled={joiningQueue || !hasActiveService}
              accessibilityRole="button"
              accessibilityLabel={
                hasActiveService
                  ? `Unirse a la cola de ${activeService?.tipo}`
                  : "Sin turno activo en este horario"
              }
            >
              {joiningQueue ? (
                <ActivityIndicator color={Colors.light.white} />
              ) : (
                <>
                  <MaterialCommunityIcons name="silverware-fork-knife" size={20} color={Colors.light.white} />
                  <Text style={styles.queueBtnText}>
                    {hasActiveService
                      ? `Unirse a la cola de ${activeService?.tipo}`
                      : "Sin servicio activo en este horario"}
                  </Text>
                </>
              )}
            </Pressable>
          )}
        </View>

        {/* Menú del día */}
        <View style={styles.menuSection}>
          <View style={styles.sectionHeaderRow}>
            <Text style={styles.sectionTitle}>MENÚ DE HOY</Text>
            {menu?.fecha ? <Text style={styles.sectionDate}>{menu.fecha}</Text> : null}
          </View>

          {menuLoading ? (
            <ActivityIndicator color={Colors.light.maroon} style={{ marginTop: 24 }} />
          ) : !menu || menu.comidas.length === 0 ? (
            <View style={styles.emptyCard}>
              <MaterialCommunityIcons name="food-off-outline" size={28} color={Colors.light.gray} />
              <Text style={styles.emptyText}>No hay menú publicado para hoy</Text>
            </View>
          ) : (
            menu.comidas.map((comida) => {
              const isExpanded = expandedMeal === comida.tipo_comida;
              return (
                <View key={comida.id} style={styles.mealCard}>
                  <Pressable
                    style={({ pressed }) => [styles.mealHeader, pressed && styles.mealHeaderPressed]}
                    onPress={() => setExpandedMeal(isExpanded ? null : comida.tipo_comida)}
                    accessibilityRole="button"
                    accessibilityLabel={`${isExpanded ? "Ocultar" : "Mostrar"} menú de ${comida.tipo_comida}`}
                  >
                    <View style={styles.mealTitleRow}>
                      <View style={styles.mealIconWrap}>
                        <MaterialCommunityIcons
                          name={MEAL_ICONS[comida.tipo_comida] ?? "food"}
                          size={18}
                          color={Colors.light.maroon}
                        />
                      </View>
                      <Text style={styles.mealTitle}>{comida.tipo_comida}</Text>
                    </View>
                    <Ionicons
                      name={isExpanded ? "chevron-up" : "chevron-down"}
                      size={18}
                      color={Colors.light.gray}
                    />
                  </Pressable>

                  {isExpanded && (
                    <View style={styles.mealBody}>
                      <View style={styles.mealDivider} />
                      {comida.platos.map((p) => (
                        <View key={p.id} style={styles.platoRow}>
                          <View style={styles.platoBullet} />
                          <Text style={styles.platoItem}>{p.nombre}</Text>
                        </View>
                      ))}

                      {comida.energia_kcal !== null && (
                        <View style={styles.nutriBox}>
                          <Text style={styles.nutriTitle}>APORTE NUTRICIONAL</Text>
                          <View style={styles.nutriChipsGrid}>
                            <NutrChip label="Energía" value={`${comida.energia_kcal} kcal`} />
                            <NutrChip label="Proteínas" value={`${comida.proteinas_g} g`} />
                            <NutrChip label="Carbohidratos" value={`${comida.carbohidratos_g} g`} />
                            <NutrChip label="Lípidos" value={`${comida.lipidos_g} g`} />
                          </View>
                        </View>
                      )}
                    </View>
                  )}
                </View>
              );
            })
          )}
        </View>

        <Text style={styles.footer}>VRAD · Universidad Nacional de Ingeniería · 2026</Text>
      </ScrollView>
    </SafeAreaView>
  );
}

function NutrChip({ label, value }: { label: string; value: string }) {
  return (
    <View style={styles.nutriChip}>
      <Text style={styles.nutriLabel}>{label}</Text>
      <Text style={styles.nutriValue}>{value}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: Colors.light.background,
  },
  pressedState: {
    opacity: 0.85,
  },
  header: {
    paddingHorizontal: 20,
    paddingTop: 18,
    paddingBottom: 24,
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  headerInfo: {
    flex: 1,
  },
  headerEyebrow: {
    color: "rgba(255,255,255,0.75)",
    fontSize: 10,
    fontWeight: "700",
    letterSpacing: 1.4,
    marginBottom: 4,
  },
  greeting: {
    color: Colors.light.white,
    fontSize: 24,
    fontWeight: "800",
  },
  codigo: {
    color: "rgba(255,255,255,0.85)",
    fontSize: 13,
    fontWeight: "600",
    marginTop: 2,
  },
  logoutBtn: {
    width: 40,
    height: 40,
    borderRadius: 12,
    backgroundColor: "rgba(255,255,255,0.16)",
    alignItems: "center",
    justifyContent: "center",
  },
  summaryRow: {
    marginHorizontal: 16,
    marginTop: 16,
    marginBottom: 12,
  },
  creditsCard: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: Colors.light.surface,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: Colors.light.border,
    padding: 16,
    elevation: 2,
    shadowColor: "#0F172A",
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.05,
    shadowRadius: 6,
  },
  iconBadge: {
    width: 44,
    height: 44,
    borderRadius: 12,
    backgroundColor: Colors.light.maroonExtraLight,
    alignItems: "center",
    justifyContent: "center",
  },
  creditsTextWrap: {
    flex: 1,
    marginLeft: 12,
  },
  creditsLabel: {
    fontSize: 10,
    color: Colors.light.gray,
    fontWeight: "700",
    letterSpacing: 1,
  },
  creditsValue: {
    fontSize: 24,
    fontWeight: "800",
    color: Colors.light.text,
    marginTop: 2,
  },
  servicePill: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 999,
    borderWidth: 1,
  },
  servicePillActive: {
    backgroundColor: "#ECFDF5",
    borderColor: "#A7F3D0",
  },
  servicePillIdle: {
    backgroundColor: Colors.light.secondary,
    borderColor: Colors.light.border,
  },
  serviceDot: {
    width: 7,
    height: 7,
    borderRadius: 4,
  },
  servicePillText: {
    fontSize: 11,
    fontWeight: "800",
    letterSpacing: 0.5,
  },
  queueSection: {
    marginHorizontal: 16,
    marginBottom: 8,
  },
  joinBtn: {
    backgroundColor: Colors.light.maroon,
    borderRadius: 14,
    paddingVertical: 16,
    paddingHorizontal: 18,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 10,
    elevation: 3,
    shadowColor: Colors.light.maroon,
    shadowOffset: { width: 0, height: 3 },
    shadowOpacity: 0.2,
    shadowRadius: 6,
  },
  joinBtnDisabled: {
    backgroundColor: Colors.light.gray,
    elevation: 0,
    shadowOpacity: 0,
  },
  viewTicketBtn: {
    backgroundColor: Colors.light.success,
    borderRadius: 14,
    paddingVertical: 16,
    paddingHorizontal: 18,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 10,
    elevation: 3,
    shadowColor: Colors.light.success,
    shadowOffset: { width: 0, height: 3 },
    shadowOpacity: 0.2,
    shadowRadius: 6,
  },
  queueBtnText: {
    color: Colors.light.white,
    fontSize: 15,
    fontWeight: "700",
  },
  menuSection: {
    marginHorizontal: 16,
    marginTop: 14,
  },
  sectionHeaderRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 12,
  },
  sectionTitle: {
    fontSize: 12,
    fontWeight: "800",
    color: Colors.light.gray,
    letterSpacing: 1.5,
  },
  sectionDate: {
    fontSize: 12,
    fontWeight: "600",
    color: Colors.light.gray,
  },
  emptyCard: {
    backgroundColor: Colors.light.surface,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: Colors.light.border,
    padding: 24,
    alignItems: "center",
    gap: 8,
  },
  emptyText: {
    color: Colors.light.gray,
    fontSize: 14,
    fontWeight: "500",
    textAlign: "center",
  },
  mealCard: {
    backgroundColor: Colors.light.surface,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: Colors.light.border,
    marginBottom: 12,
    overflow: "hidden",
    elevation: 1,
    shadowColor: "#0F172A",
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.04,
    shadowRadius: 4,
  },
  mealHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    padding: 16,
  },
  mealHeaderPressed: {
    backgroundColor: Colors.light.secondary,
  },
  mealTitleRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
  },
  mealIconWrap: {
    width: 32,
    height: 32,
    borderRadius: 10,
    backgroundColor: Colors.light.maroonExtraLight,
    alignItems: "center",
    justifyContent: "center",
  },
  mealTitle: {
    fontSize: 15,
    fontWeight: "800",
    color: Colors.light.text,
    letterSpacing: 0.6,
  },
  mealBody: {
    paddingHorizontal: 16,
    paddingBottom: 16,
  },
  mealDivider: {
    height: 1,
    backgroundColor: Colors.light.border,
    marginBottom: 12,
  },
  platoRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    marginBottom: 8,
  },
  platoBullet: {
    width: 6,
    height: 6,
    borderRadius: 3,
    backgroundColor: Colors.light.maroon,
  },
  platoItem: {
    flex: 1,
    fontSize: 14,
    color: Colors.light.text,
    fontWeight: "500",
  },
  nutriBox: {
    backgroundColor: Colors.light.secondary,
    borderRadius: 12,
    padding: 12,
    marginTop: 10,
  },
  nutriTitle: {
    fontSize: 10,
    fontWeight: "800",
    color: Colors.light.gray,
    letterSpacing: 1.2,
    marginBottom: 10,
  },
  nutriChipsGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 8,
  },
  nutriChip: {
    width: "48%",
    backgroundColor: Colors.light.surface,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: Colors.light.border,
    paddingVertical: 8,
    paddingHorizontal: 10,
  },
  nutriLabel: {
    fontSize: 11,
    color: Colors.light.gray,
    fontWeight: "600",
  },
  nutriValue: {
    fontSize: 14,
    color: Colors.light.maroon,
    fontWeight: "800",
    marginTop: 2,
  },
  footer: {
    textAlign: "center",
    color: Colors.light.gray,
    fontSize: 11,
    fontWeight: "500",
    marginVertical: 24,
  },
});
