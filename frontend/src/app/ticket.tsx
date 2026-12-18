import { MaterialCommunityIcons, Ionicons } from "@expo/vector-icons";
import { router } from "expo-router";
import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  ActivityIndicator,
  Modal,
  Pressable,
  StatusBar,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Colors } from "../constants/theme";
import { useUser } from "../constants/UserContext";

import { API_URL, WS_URL, NGROK_HEADERS } from "../constants/api";

const PING_MS = 150_000;

const ESTADO_COLOR: Record<string, string> = {
  ESPERANDO: Colors.light.maroon,
  LLAMADO: Colors.light.warning,
  ATENDIDO: Colors.light.success,
  CANCELADO: Colors.light.error,
};

const ESTADO_ICON: Record<string, keyof typeof MaterialCommunityIcons.glyphMap> = {
  ESPERANDO: "clock-outline",
  LLAMADO: "bell-ring-outline",
  ATENDIDO: "check-circle-outline",
  CANCELADO: "close-circle-outline",
};

export default function TicketScreen() {
  const { user, setQueue } = useUser();
  const queue = user?.queue;

  const [estado, setEstado] = useState(queue?.estado ?? "ESPERANDO");
  const [posicion, setPosicion] = useState(queue?.posicion ?? 0);
  const [turnoActual, setTurnoActual] = useState(0);
  const [wsConnected, setWsConnected] = useState(false);
  const [refreshingStatus, setRefreshingStatus] = useState(false);
  const [pingModal, setPingModal] = useState(false);
  const [leaveModal, setLeaveModal] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [confirmError, setConfirmError] = useState(false);

  const ws = useRef<WebSocket | null>(null);
  const pingTimer = useRef<ReturnType<typeof setInterval> | null>(null);
  const pingTimeout = useRef<ReturnType<typeof setTimeout> | null>(null);

  const cleanup = useCallback(() => {
    pingTimer.current && clearInterval(pingTimer.current);
    pingTimeout.current && clearTimeout(pingTimeout.current);
    ws.current?.close();
  }, []);

  const fetchStatus = useCallback(async () => {
    if (!user?.sid) return;
    setRefreshingStatus(true);
    try {
      const res = await fetch(`${API_URL}/queue/status?sid=${user.sid}`, {
        headers: NGROK_HEADERS,
      });
      const data = await res.json();
      if (res.ok) {
        setEstado(data.estado);
        setPosicion(data.posicion);
        setTurnoActual(data.turno_actual);
        setQueue(
          queue
            ? {
                ...queue,
                estado: data.estado,
                posicion: data.posicion,
                turno_asignado: data.turno_asignado ?? queue.turno_asignado,
              }
            : null
        );
      }
    } catch {
      // mantiene el estado actual si falla la red
    } finally {
      setRefreshingStatus(false);
    }
  }, [user?.sid, queue, setQueue]);

  useEffect(() => {
    if (!user?.sid || !queue) return;
    connectWS();
    fetchStatus();
    return () => cleanup();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const connectWS = () => {
    if (!user?.sid) return;
    const socket = new WebSocket(`${WS_URL}/queue/ws/${user.sid}`);
    ws.current = socket;

    socket.onopen = () => {
      setWsConnected(true);
      startHeartbeat();
    };

    socket.onmessage = (e) => {
      try {
        const msg = JSON.parse(e.data);
        handleWsMessage(msg);
      } catch {}
    };

    socket.onclose = () => {
      setWsConnected(false);
      pingTimer.current && clearInterval(pingTimer.current);
    };

    socket.onerror = () => setWsConnected(false);
  };

  const startHeartbeat = () => {
    pingTimer.current = setInterval(() => {
      ws.current?.send(JSON.stringify({ type: "ping" }));
    }, PING_MS);
  };

  const handleWsMessage = (msg: any) => {
    switch (msg.type) {
      case "ping_request":
        setPingModal(true);
        pingTimeout.current = setTimeout(() => setPingModal(false), 180_000);
        break;
      case "llamado":
        setEstado("LLAMADO");
        setQueue(queue ? { ...queue, estado: "LLAMADO" } : null);
        break;
      case "estado":
        setEstado(msg.estado);
        setQueue(queue ? { ...queue, estado: msg.estado } : null);
        break;
      case "cancelado":
        setEstado("CANCELADO");
        break;
    }
  };

  const handleConfirm = async () => {
    if (!user?.sid || confirming) return;
    setConfirming(true);
    setConfirmError(false);
    pingTimeout.current && clearTimeout(pingTimeout.current);
    setPingModal(false);
    try {
      const res = await fetch(`${API_URL}/queue/confirm`, {
        method: "POST",
        headers: NGROK_HEADERS,
        body: JSON.stringify({ sid: user.sid }),
      });
      const data = await res.json();
      setEstado(data.estado);
      setQueue(
        queue
          ? {
              ...queue,
              estado: data.estado,
              turno_asignado: data.turno_asignado ?? queue.turno_asignado,
            }
          : null
      );
    } catch {
      setConfirmError(true);
    } finally {
      setConfirming(false);
    }
  };

  const handleLeave = async () => {
    setLeaveModal(false);
    try {
      await fetch(`${API_URL}/queue/leave`, {
        method: "POST",
        headers: NGROK_HEADERS,
        body: JSON.stringify({ sid: user?.sid }),
      });
    } catch {}
    cleanup();
    setQueue(null);
    router.replace("/home");
  };

  if (!queue) {
    return (
      <SafeAreaView style={styles.center}>
        <MaterialCommunityIcons name="ticket-outline" size={44} color={Colors.light.gray} />
        <Text style={styles.emptyTitle}>No tienes turno activo</Text>
        <Pressable
          onPress={() => router.replace("/home")}
          accessibilityRole="button"
          accessibilityLabel="Volver al inicio"
          style={({ pressed }) => [styles.emptyBtn, pressed && styles.pressedState]}
        >
          <Text style={styles.emptyBtnText}>Volver al inicio</Text>
        </Pressable>
      </SafeAreaView>
    );
  }

  const color = ESTADO_COLOR[estado] ?? Colors.light.maroon;

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: color }]}>
      <StatusBar barStyle="light-content" backgroundColor={color} />

      {/* Header */}
      <View style={styles.header}>
        <Pressable
          onPress={() => router.replace("/home")}
          hitSlop={{ top: 12, bottom: 12, left: 12, right: 12 }}
          accessibilityRole="button"
          accessibilityLabel="Volver al inicio"
          style={({ pressed }) => [styles.iconBtn, pressed && styles.pressedState]}
        >
          <Ionicons name="arrow-back" size={22} color={Colors.light.white} />
        </Pressable>

        <Text style={styles.headerTitle}>TICKET DIGITAL</Text>

        <View
          style={styles.wsBadge}
          accessibilityLabel={wsConnected ? "Conectado en tiempo real" : "Sin conexión en tiempo real"}
        >
          <View style={[styles.wsDot, { backgroundColor: wsConnected ? "#4ADE80" : "#FCA5A5" }]} />
          <Text style={styles.wsBadgeText}>{wsConnected ? "En vivo" : "Offline"}</Text>
        </View>
      </View>

      {/* Ticket card */}
      <View style={styles.card}>
        <View style={styles.turnoSection}>
          <Text style={styles.turnoLabel}>
            {estado === "ATENDIDO" ? "TU TURNO ASIGNADO" : "TU POSICIÓN EN COLA"}
          </Text>
          <Text style={[styles.turnoNumber, { color }]}>
            {estado === "ATENDIDO" ? (queue.turno_asignado ?? "—") : queue.numero_turno}
          </Text>
          <View style={[styles.estadoBadge, { backgroundColor: color + "1A" }]}>
            <MaterialCommunityIcons
              name={ESTADO_ICON[estado] ?? "clock-outline"}
              size={16}
              color={color}
            />
            <Text style={[styles.estadoText, { color }]}>{estado}</Text>
          </View>
        </View>

        <View style={styles.divider} />

        {/* Info */}
        <View style={styles.infoRow}>
          <InfoItem label="SERVICIO" value={queue.tipo} />
          <InfoItem label="TURNOS ANTES" value={`${posicion}`} />
          <InfoItem label="TURNO ACTUAL" value={`${turnoActual}`} />
        </View>

        <View style={styles.divider} />

        {/* Acciones */}
        {estado === "LLAMADO" && (
          <>
            <Pressable
              style={({ pressed }) => [
                styles.confirmBtn,
                { backgroundColor: color },
                (confirming || pressed) && styles.pressedState,
              ]}
              onPress={handleConfirm}
              disabled={confirming}
              accessibilityRole="button"
              accessibilityLabel="Confirmar presencia en el comedor"
            >
              {confirming ? (
                <ActivityIndicator color={Colors.light.white} />
              ) : (
                <View style={styles.btnContentRow}>
                  <MaterialCommunityIcons name="check-circle-outline" size={20} color={Colors.light.white} />
                  <Text style={styles.confirmBtnText}>Confirmar presencia</Text>
                </View>
              )}
            </Pressable>
            {confirmError && (
              <Text style={styles.errorText}>No se pudo confirmar. Intenta de nuevo.</Text>
            )}
          </>
        )}

        {(estado === "ESPERANDO" || estado === "LLAMADO") && (
          <Pressable
            style={({ pressed }) => [styles.leaveBtn, pressed && styles.pressedState]}
            onPress={() => setLeaveModal(true)}
            accessibilityRole="button"
            accessibilityLabel="Salir de la cola"
          >
            <Text style={styles.leaveBtnText}>Salir de la cola</Text>
          </Pressable>
        )}

        {estado === "ATENDIDO" && (
          <Pressable
            style={({ pressed }) => [
              styles.confirmBtn,
              { backgroundColor: Colors.light.success },
              pressed && styles.pressedState,
            ]}
            onPress={() => router.replace("/home")}
            accessibilityRole="button"
            accessibilityLabel="Volver al inicio"
          >
            <Text style={styles.confirmBtnText}>Volver al inicio</Text>
          </Pressable>
        )}

        {estado === "CANCELADO" && (
          <Pressable
            style={({ pressed }) => [
              styles.confirmBtn,
              { backgroundColor: Colors.light.error },
              pressed && styles.pressedState,
            ]}
            onPress={() => {
              cleanup();
              setQueue(null);
              router.replace("/home");
            }}
            accessibilityRole="button"
            accessibilityLabel="Volver al inicio"
          >
            <Text style={styles.confirmBtnText}>Volver al inicio</Text>
          </Pressable>
        )}
      </View>

      {/* Footer: estado + refresco manual */}
      <View style={styles.footerRow}>
        <Text style={styles.hint}>
          {wsConnected ? "Actualización automática activa" : "Sin conexión en tiempo real"}
        </Text>
        <Pressable
          onPress={fetchStatus}
          disabled={refreshingStatus}
          hitSlop={{ top: 8, bottom: 8, left: 8, right: 8 }}
          accessibilityRole="button"
          accessibilityLabel="Actualizar estado del ticket"
          style={({ pressed }) => [styles.syncBtn, pressed && styles.pressedState]}
        >
          <Ionicons name="refresh" size={14} color={Colors.light.white} />
          <Text style={styles.syncBtnText}>{refreshingStatus ? "Actualizando..." : "Actualizar"}</Text>
        </Pressable>
      </View>

      {/* Modal: ¿Sigues en la cola? */}
      <Modal visible={pingModal} transparent animationType="fade">
        <View style={styles.modalOverlay}>
          <View style={styles.modalCard}>
            <MaterialCommunityIcons name="help-circle-outline" size={48} color={Colors.light.maroon} />
            <Text style={styles.modalTitle}>¿Sigues en la cola?</Text>
            <Text style={styles.modalBody}>
              Confirma tu presencia para mantener tu turno #{queue.numero_turno}.
            </Text>
            <Pressable
              style={({ pressed }) => [
                styles.confirmBtn,
                { backgroundColor: Colors.light.maroon, marginTop: 16, width: "100%" },
                pressed && styles.pressedState,
              ]}
              onPress={() => {
                pingTimeout.current && clearTimeout(pingTimeout.current);
                setPingModal(false);
                ws.current?.send(JSON.stringify({ type: "ping" }));
              }}
              accessibilityRole="button"
              accessibilityLabel="Confirmar que sigo en la cola"
            >
              <Text style={styles.confirmBtnText}>Sigo aquí</Text>
            </Pressable>
          </View>
        </View>
      </Modal>

      {/* Modal: Confirmar salida */}
      <Modal visible={leaveModal} transparent animationType="fade">
        <View style={styles.modalOverlay}>
          <View style={styles.modalCard}>
            <MaterialCommunityIcons name="exit-run" size={48} color={Colors.light.error} />
            <Text style={styles.modalTitle}>¿Salir de la cola?</Text>
            <Text style={styles.modalBody}>
              Perderás tu turno #{queue.numero_turno} y no podrás recuperarlo.
            </Text>
            <Pressable
              style={({ pressed }) => [
                styles.confirmBtn,
                { backgroundColor: Colors.light.error, marginTop: 16, width: "100%" },
                pressed && styles.pressedState,
              ]}
              onPress={handleLeave}
              accessibilityRole="button"
              accessibilityLabel="Confirmar salida de la cola"
            >
              <Text style={styles.confirmBtnText}>Sí, salir</Text>
            </Pressable>
            <Pressable
              style={({ pressed }) => [styles.leaveBtn, { marginTop: 8 }, pressed && styles.pressedState]}
              onPress={() => setLeaveModal(false)}
              accessibilityRole="button"
              accessibilityLabel="Cancelar salida de la cola"
            >
              <Text style={[styles.leaveBtnText, { color: Colors.light.maroon }]}>Cancelar</Text>
            </Pressable>
          </View>
        </View>
      </Modal>
    </SafeAreaView>
  );
}

function InfoItem({ label, value }: { label: string; value: string }) {
  return (
    <View style={styles.infoItem}>
      <Text style={styles.infoLabel}>{label}</Text>
      <Text style={styles.infoValue}>{value}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  pressedState: { opacity: 0.82 },
  center: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: Colors.light.background,
    padding: 24,
    gap: 10,
  },
  emptyTitle: {
    color: Colors.light.gray,
    fontSize: 16,
    fontWeight: "600",
  },
  emptyBtn: {
    marginTop: 8,
    paddingHorizontal: 20,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: Colors.light.maroon,
  },
  emptyBtnText: {
    color: Colors.light.white,
    fontWeight: "700",
    fontSize: 14,
  },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 18,
    paddingVertical: 16,
  },
  iconBtn: {
    width: 38,
    height: 38,
    borderRadius: 12,
    backgroundColor: "rgba(255,255,255,0.16)",
    alignItems: "center",
    justifyContent: "center",
  },
  headerTitle: {
    color: Colors.light.white,
    fontSize: 15,
    fontWeight: "800",
    letterSpacing: 1.2,
  },
  wsBadge: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    backgroundColor: "rgba(0,0,0,0.2)",
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 999,
  },
  wsDot: { width: 8, height: 8, borderRadius: 4 },
  wsBadgeText: { color: Colors.light.white, fontSize: 11, fontWeight: "700" },
  card: {
    backgroundColor: Colors.light.surface,
    borderRadius: 24,
    margin: 16,
    padding: 26,
    elevation: 10,
    shadowColor: "#0F172A",
    shadowOffset: { width: 0, height: 6 },
    shadowOpacity: 0.16,
    shadowRadius: 12,
  },
  turnoSection: { alignItems: "center", paddingVertical: 10 },
  turnoLabel: {
    fontSize: 11,
    fontWeight: "800",
    color: Colors.light.gray,
    letterSpacing: 1.8,
  },
  turnoNumber: { fontSize: 84, fontWeight: "900", lineHeight: 92 },
  estadoBadge: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 14,
    paddingVertical: 6,
    borderRadius: 999,
    marginTop: 8,
  },
  estadoText: { fontWeight: "800", fontSize: 12, letterSpacing: 0.6 },
  divider: { height: 1, backgroundColor: Colors.light.border, marginVertical: 18 },
  infoRow: { flexDirection: "row", justifyContent: "space-around" },
  infoItem: { alignItems: "center" },
  infoLabel: { fontSize: 10, color: Colors.light.gray, fontWeight: "700", letterSpacing: 1 },
  infoValue: { fontSize: 18, fontWeight: "800", color: Colors.light.text, marginTop: 4 },
  confirmBtn: { borderRadius: 14, padding: 16, alignItems: "center", marginTop: 8 },
  btnContentRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  confirmBtnText: { color: Colors.light.white, fontWeight: "700", fontSize: 16 },
  leaveBtn: { alignItems: "center", marginTop: 14, padding: 10 },
  leaveBtnText: { color: Colors.light.gray, fontWeight: "600", fontSize: 14 },
  errorText: {
    color: Colors.light.error,
    fontSize: 13,
    textAlign: "center",
    marginTop: 8,
    fontWeight: "600",
  },
  footerRow: {
    alignItems: "center",
    gap: 8,
    marginTop: 4,
    marginBottom: 16,
  },
  hint: { color: "rgba(255,255,255,0.8)", textAlign: "center", fontSize: 12, fontWeight: "500" },
  syncBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    backgroundColor: "rgba(0,0,0,0.18)",
    paddingHorizontal: 14,
    paddingVertical: 7,
    borderRadius: 999,
  },
  syncBtnText: { color: Colors.light.white, fontSize: 12, fontWeight: "700" },
  modalOverlay: {
    flex: 1,
    backgroundColor: "rgba(15,23,42,0.55)",
    alignItems: "center",
    justifyContent: "center",
  },
  modalCard: {
    backgroundColor: Colors.light.surface,
    borderRadius: 24,
    padding: 28,
    width: "82%",
    alignItems: "center",
  },
  modalTitle: { fontSize: 20, fontWeight: "800", color: Colors.light.text, marginTop: 12 },
  modalBody: {
    fontSize: 14,
    color: Colors.light.gray,
    textAlign: "center",
    marginTop: 8,
    lineHeight: 20,
  },
});
