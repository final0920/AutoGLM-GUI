import { createFileRoute } from '@tanstack/react-router';
import * as React from 'react';
import { useState, useEffect, useCallback } from 'react';
import {
  connectWifi,
  disconnectWifi,
  listDevices,
  getConfig,
  saveConfig,
  getBossConfig,
  saveBossConfig,
  getBossRecords,
  getBossStats,
  startBossApply,
  stopBossApply,
  type Device,
  type ConfigSaveRequest,
  type BossConfig,
  type ApplyRecord,
  type BossStatsResponse,
} from '../api';
import { DeviceSidebar, type ViewMode } from '../components/DeviceSidebar';
import { DevicePanel } from '../components/DevicePanel';
import { BossConfigPanel, type BossConfig as BossConfigType } from '../components/BossConfigPanel';
import { BossProgressView, type BossProgress } from '../components/BossProgressView';
import { BossRecordList } from '../components/BossRecordList';
import { Toast, type ToastType } from '../components/Toast';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '@/components/ui/dialog';
import { Label } from '@/components/ui/label';
import {
  Settings,
  CheckCircle2,
  AlertCircle,
  Eye,
  EyeOff,
  Server,
  Briefcase,
} from 'lucide-react';
import { useTranslation } from '../lib/i18n-context';

// 预设配置选项
const PRESET_CONFIGS = [
  {
    name: 'bigmodel',
    config: {
      base_url: 'https://open.bigmodel.cn/api/paas/v4',
      model_name: 'autoglm-phone',
      api_key: '',
    },
  },
  {
    name: 'modelscope',
    config: {
      base_url: 'https://api-inference.modelscope.cn/v1',
      model_name: 'ZhipuAI/AutoGLM-Phone-9B',
      api_key: '',
    },
  },
  {
    name: 'custom',
    config: {
      base_url: '',
      model_name: 'autoglm-phone-9b',
      api_key: '',
    },
  },
] as const;

export const Route = createFileRoute('/chat')({
  component: ChatComponent,
});

function ChatComponent() {
  const t = useTranslation();
  const [devices, setDevices] = useState<Device[]>([]);
  const [currentDeviceId, setCurrentDeviceId] = useState<string>('');
  const [viewMode, setViewMode] = useState<ViewMode>('chat');
  const [toast, setToast] = useState<{
    message: string;
    type: ToastType;
    visible: boolean;
  }>({ message: '', type: 'info', visible: false });

  const showToast = (message: string, type: ToastType = 'info') => {
    setToast({ message, type, visible: true });
  };

  const [config, setConfig] = useState<ConfigSaveRequest | null>(null);
  const [showConfig, setShowConfig] = useState(false);
  const [showApiKey, setShowApiKey] = useState(false);
  const [tempConfig, setTempConfig] = useState({
    base_url: '',
    model_name: '',
    api_key: '',
  });

  // Boss 相关状态
  const [bossConfig, setBossConfig] = useState<BossConfig | null>(null);
  const [bossRecords, setBossRecords] = useState<ApplyRecord[]>([]);
  const [bossStats, setBossStats] = useState<BossStatsResponse | null>(null);
  const [bossFilterDate, setBossFilterDate] = useState(new Date().toISOString().split('T')[0]);
  const [bossLoading, setBossLoading] = useState(false);
  const [bossProgress, setBossProgress] = useState<BossProgress>({
    scanned_count: 0,
    applied_count: 0,
    skipped_count: 0,
    status: 'idle',
    current_job: null,
  });

  useEffect(() => {
    const loadConfiguration = async () => {
      try {
        const data = await getConfig();
        setConfig({
          base_url: data.base_url,
          model_name: data.model_name,
          api_key: data.api_key || undefined,
        });
        setTempConfig({
          base_url: data.base_url,
          model_name: data.model_name,
          api_key: data.api_key || '',
        });

        if (!data.base_url) {
          setShowConfig(true);
        }
      } catch (err) {
        console.error('Failed to load config:', err);
        setShowConfig(true);
      }
    };

    loadConfiguration();
  }, []);

  useEffect(() => {
    const loadDevices = async () => {
      try {
        const response = await listDevices();

        const deviceMap = new Map<string, Device>();
        const serialMap = new Map<string, Device[]>();

        for (const device of response.devices) {
          if (device.serial) {
            const group = serialMap.get(device.serial) || [];
            group.push(device);
            serialMap.set(device.serial, group);
          } else {
            deviceMap.set(device.id, device);
          }
        }

        Array.from(serialMap.values()).forEach(devices => {
          const remoteDevice = devices.find(
            (d: Device) => d.connection_type === 'remote'
          );
          const selectedDevice = remoteDevice || devices[0];
          deviceMap.set(selectedDevice.id, selectedDevice);
        });

        const filteredDevices = Array.from(deviceMap.values());
        setDevices(filteredDevices);

        if (filteredDevices.length > 0 && !currentDeviceId) {
          setCurrentDeviceId(filteredDevices[0].id);
        }

        if (
          currentDeviceId &&
          !filteredDevices.find(d => d.id === currentDeviceId)
        ) {
          setCurrentDeviceId(filteredDevices[0]?.id || '');
        }
      } catch (error) {
        console.error('Failed to load devices:', error);
      }
    };

    loadDevices();
    const interval = setInterval(loadDevices, 3000);
    return () => clearInterval(interval);
  }, [currentDeviceId]);

  const handleSaveConfig = async () => {
    if (!tempConfig.base_url) {
      showToast(t.chat.baseUrlRequired, 'error');
      return;
    }

    try {
      await saveConfig({
        base_url: tempConfig.base_url,
        model_name: tempConfig.model_name || 'autoglm-phone-9b',
        api_key: tempConfig.api_key || undefined,
      });

      setConfig({
        base_url: tempConfig.base_url,
        model_name: tempConfig.model_name,
        api_key: tempConfig.api_key || undefined,
      });
      setShowConfig(false);
      showToast(t.toasts.configSaved, 'success');
    } catch (err) {
      console.error('Failed to save config:', err);
      showToast(
        `Failed to save: ${err instanceof Error ? err.message : 'Unknown error'}`,
        'error'
      );
    }
  };

  const handleConnectWifi = async (deviceId: string) => {
    try {
      const res = await connectWifi({ device_id: deviceId });
      if (res.success && res.device_id) {
        setCurrentDeviceId(res.device_id);
        showToast(t.toasts.wifiConnected, 'success');
      } else if (!res.success) {
        showToast(
          res.message || res.error || t.toasts.connectionFailed,
          'error'
        );
      }
    } catch (e) {
      showToast(t.toasts.wifiConnectionError, 'error');
      console.error('Connect WiFi error:', e);
    }
  };

  const handleDisconnectWifi = async (deviceId: string) => {
    try {
      const res = await disconnectWifi(deviceId);
      if (res.success) {
        showToast(t.toasts.wifiDisconnected, 'success');
      } else {
        showToast(
          res.message || res.error || t.toasts.disconnectFailed,
          'error'
        );
      }
    } catch (e) {
      showToast(t.toasts.wifiDisconnectError, 'error');
      console.error('Disconnect WiFi error:', e);
    }
  };

  // Boss 相关函数
  const loadBossConfig = useCallback(async () => {
    try {
      const res = await getBossConfig();
      setBossConfig(res.config);
    } catch (e) {
      console.error('加载 Boss 配置失败:', e);
    }
  }, []);

  const loadBossRecords = useCallback(async () => {
    try {
      const res = await getBossRecords(bossFilterDate);
      setBossRecords(res.records);
    } catch (e) {
      console.error('加载 Boss 记录失败:', e);
    }
  }, [bossFilterDate]);

  const loadBossStats = useCallback(async () => {
    try {
      const res = await getBossStats();
      setBossStats(res);
    } catch (e) {
      console.error('加载 Boss 统计失败:', e);
    }
  }, []);

  // 切换到 Boss 模式时加载数据
  useEffect(() => {
    if (viewMode === 'boss') {
      loadBossConfig();
      loadBossStats();
      loadBossRecords();
    }
  }, [viewMode, loadBossConfig, loadBossStats, loadBossRecords]);

  const handleSaveBossConfig = async (newConfig: BossConfigType) => {
    setBossLoading(true);
    try {
      await saveBossConfig(newConfig);
      setBossConfig(newConfig);
      showToast('配置已保存', 'success');
    } finally {
      setBossLoading(false);
    }
  };

  const handleBossStart = async () => {
    if (!currentDeviceId) {
      showToast('请先选择设备', 'error');
      return;
    }
    if (!bossConfig) {
      showToast('请先配置投递条件', 'error');
      return;
    }

    try {
      const res = await startBossApply(currentDeviceId);
      if (res.success) {
        setBossProgress(prev => ({ ...prev, status: 'running' }));
        showToast('投递任务已启动', 'success');
      } else {
        showToast(res.message, 'error');
      }
    } catch (e) {
      showToast(e instanceof Error ? e.message : '启动失败', 'error');
    }
  };

  const handleBossStop = async () => {
    if (!currentDeviceId) return;

    try {
      const res = await stopBossApply(currentDeviceId);
      if (res.success) {
        setBossProgress(prev => ({
          ...prev,
          status: 'stopped',
          ...(res.result || {}),
        }));
        showToast('投递已停止', 'info');
        loadBossStats();
        loadBossRecords();
      }
    } catch (e) {
      showToast(e instanceof Error ? e.message : '停止失败', 'error');
    }
  };

  return (
    <div className="h-full flex relative min-h-0">
      {toast.visible && (
        <Toast
          message={toast.message}
          type={toast.type}
          onClose={() => setToast(prev => ({ ...prev, visible: false }))}
        />
      )}

      {/* Config Dialog */}
      <Dialog open={showConfig} onOpenChange={setShowConfig}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Settings className="w-5 h-5 text-[#1d9bf0]" />
              {t.chat.configuration}
            </DialogTitle>
            <DialogDescription>{t.chat.configureApi}</DialogDescription>
          </DialogHeader>

          <div className="space-y-4 py-4">
            {/* 预设配置选项 */}
            <div className="space-y-2">
              <Label className="text-sm font-medium">
                {t.chat.selectPreset}
              </Label>
              <div className="grid grid-cols-1 gap-2">
                {PRESET_CONFIGS.map(preset => (
                  <button
                    key={preset.name}
                    type="button"
                    onClick={() =>
                      setTempConfig({
                        base_url: preset.config.base_url,
                        model_name: preset.config.model_name,
                        api_key: preset.config.api_key,
                      })
                    }
                    className={`text-left p-3 rounded-lg border transition-all ${
                      tempConfig.base_url === preset.config.base_url &&
                      (preset.name !== 'custom' ||
                        (preset.name === 'custom' &&
                          tempConfig.base_url === ''))
                        ? 'border-[#1d9bf0] bg-[#1d9bf0]/5'
                        : 'border-slate-200 dark:border-slate-700 hover:border-[#1d9bf0]/50 hover:bg-slate-50 dark:hover:bg-slate-800/50'
                    }`}
                  >
                    <div className="flex items-center gap-2">
                      <Server
                        className={`w-4 h-4 ${
                          tempConfig.base_url === preset.config.base_url &&
                          (preset.name !== 'custom' ||
                            (preset.name === 'custom' &&
                              tempConfig.base_url === ''))
                            ? 'text-[#1d9bf0]'
                            : 'text-slate-400 dark:text-slate-500'
                        }`}
                      />
                      <span className="font-medium text-sm text-slate-900 dark:text-slate-100">
                        {
                          t.presetConfigs[
                            preset.name as keyof typeof t.presetConfigs
                          ].name
                        }
                      </span>
                    </div>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 ml-6">
                      {
                        t.presetConfigs[
                          preset.name as keyof typeof t.presetConfigs
                        ].description
                      }
                    </p>
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="base_url">{t.chat.baseUrl} *</Label>
              <Input
                id="base_url"
                value={tempConfig.base_url}
                onChange={e =>
                  setTempConfig({ ...tempConfig, base_url: e.target.value })
                }
                placeholder="http://localhost:8080/v1"
              />
              {!tempConfig.base_url && (
                <p className="text-xs text-red-500 flex items-center gap-1">
                  <AlertCircle className="w-3 h-3" />
                  {t.chat.baseUrlRequired}
                </p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="api_key">{t.chat.apiKey}</Label>
              <div className="relative">
                <Input
                  id="api_key"
                  type={showApiKey ? 'text' : 'password'}
                  value={tempConfig.api_key}
                  onChange={e =>
                    setTempConfig({ ...tempConfig, api_key: e.target.value })
                  }
                  placeholder="Leave empty if not required"
                  className="pr-10"
                />
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  onClick={() => setShowApiKey(!showApiKey)}
                  className="absolute right-0 top-0 h-full px-3 hover:bg-transparent"
                >
                  {showApiKey ? (
                    <EyeOff className="w-4 h-4 text-slate-400" />
                  ) : (
                    <Eye className="w-4 h-4 text-slate-400" />
                  )}
                </Button>
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="model_name">{t.chat.modelName}</Label>
              <Input
                id="model_name"
                value={tempConfig.model_name}
                onChange={e =>
                  setTempConfig({ ...tempConfig, model_name: e.target.value })
                }
                placeholder="autoglm-phone-9b"
              />
            </div>
          </div>

          <DialogFooter className="sm:justify-between gap-2">
            <Button
              variant="outline"
              onClick={() => {
                setShowConfig(false);
                if (config) {
                  setTempConfig({
                    base_url: config.base_url,
                    model_name: config.model_name,
                    api_key: config.api_key || '',
                  });
                }
              }}
            >
              {t.chat.cancel}
            </Button>
            <Button onClick={handleSaveConfig} variant="twitter">
              <CheckCircle2 className="w-4 h-4 mr-2" />
              {t.chat.saveConfig}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Sidebar */}
      <DeviceSidebar
        devices={devices}
        currentDeviceId={currentDeviceId}
        onSelectDevice={setCurrentDeviceId}
        onOpenConfig={() => setShowConfig(true)}
        onConnectWifi={handleConnectWifi}
        onDisconnectWifi={handleDisconnectWifi}
        viewMode={viewMode}
        onViewModeChange={setViewMode}
      />

      {/* Main content */}
      <div className="flex-1 flex items-stretch justify-center min-h-0 px-4 py-4">
        {viewMode === 'boss' ? (
          /* Boss 模式 */
          <div className="w-full max-w-7xl flex flex-col gap-4 overflow-auto pb-4">
            {/* Boss 页面标题 */}
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-full bg-green-100 dark:bg-green-900/30">
                <Briefcase className="h-5 w-5 text-green-600" />
              </div>
              <div>
                <h1 className="text-xl font-bold">Boss 直聘自动投递</h1>
                <p className="text-sm text-muted-foreground">
                  配置筛选条件，AI 智能匹配投递
                </p>
              </div>
            </div>

            {/* Boss 主内容区 - 左侧40%，右侧60% */}
            <div className="grid grid-cols-1 lg:grid-cols-5 gap-4 flex-1">
              {/* 左侧：配置面板 (2/5 = 40%) */}
              <div className="lg:col-span-2">
                <BossConfigPanel
                  config={bossConfig}
                  onSave={handleSaveBossConfig}
                  loading={bossLoading}
                />
              </div>

              {/* 右侧：进度和记录 (3/5 = 60%) */}
              <div className="lg:col-span-3 flex flex-col gap-4">
                <BossProgressView
                  progress={bossProgress}
                  stats={bossStats}
                  onStart={handleBossStart}
                  onStop={handleBossStop}
                  disabled={!bossConfig || !currentDeviceId}
                />
                <BossRecordList
                  records={bossRecords}
                  filterDate={bossFilterDate}
                  onFilterDateChange={setBossFilterDate}
                  className="flex-1"
                />
              </div>
            </div>
          </div>
        ) : devices.length === 0 ? (
          <div className="flex-1 flex items-center justify-center bg-slate-50 dark:bg-slate-950">
            <div className="text-center">
              <div className="flex h-20 w-20 items-center justify-center rounded-full bg-slate-100 dark:bg-slate-800 mx-auto mb-4">
                <svg
                  className="w-10 h-10 text-slate-400"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={1.5}
                    d="M12 18h.01M8 21h8a2 2 0 002-2V5a2 2 0 00-2-2H8a2 2 0 00-2 2v14a2 2 0 002 2z"
                  />
                </svg>
              </div>
              <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100 mb-2">
                {t.chat.welcomeTitle}
              </h3>
              <p className="text-slate-500 dark:text-slate-400">
                {t.chat.connectDevice}
              </p>
            </div>
          </div>
        ) : (
          devices.map(device => (
            <div
              key={device.id}
              className={`w-full max-w-7xl flex items-stretch justify-center min-h-0 ${
                device.id === currentDeviceId ? '' : 'hidden'
              }`}
            >
              <DevicePanel
                deviceId={device.id}
                deviceName={device.model}
                config={config}
                isVisible={device.id === currentDeviceId}
                isConfigured={!!config?.base_url}
              />
            </div>
          ))
        )}
      </div>
    </div>
  );
}
