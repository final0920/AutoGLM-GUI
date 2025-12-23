import React, { useState, useEffect } from 'react';
import { Settings, Save, AlertCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Slider } from '@/components/ui/slider';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

export interface BossConfig {
  city: string;
  job_title: string;
  salary_min: number | null;
  salary_max: number | null;
  company_sizes: string[];
  experience: string | null;
  resume_summary: string;
  match_threshold: number;
  daily_limit: number;
}

interface BossConfigPanelProps {
  config: BossConfig | null;
  onSave: (config: BossConfig) => Promise<void>;
  loading?: boolean;
}

const COMPANY_SIZES = [
  '0-20人',
  '20-99人',
  '100-499人',
  '500-999人',
  '1000-9999人',
  '10000人以上',
];

const EXPERIENCE_OPTIONS = [
  { value: '', label: '不限' },
  { value: '应届', label: '应届' },
  { value: '1-3年', label: '1-3年' },
  { value: '3-5年', label: '3-5年' },
  { value: '5-10年', label: '5-10年' },
  { value: '10年以上', label: '10年以上' },
];

export function BossConfigPanel({
  config,
  onSave,
  loading,
}: BossConfigPanelProps) {
  const [formData, setFormData] = useState<BossConfig>({
    city: '',
    job_title: '',
    salary_min: null,
    salary_max: null,
    company_sizes: [],
    experience: null,
    resume_summary: '',
    match_threshold: 60,
    daily_limit: 50,
  });
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (config) {
      setFormData(config);
    }
  }, [config]);

  const handleSave = async () => {
    setError(null);

    // 验证必填字段
    if (!formData.city.trim()) {
      setError('请填写城市');
      return;
    }
    if (!formData.job_title.trim()) {
      setError('请填写岗位关键词');
      return;
    }
    if (!formData.resume_summary.trim()) {
      setError('请填写简历摘要');
      return;
    }

    // 验证薪资范围
    if (
      formData.salary_min !== null &&
      formData.salary_max !== null &&
      formData.salary_min > formData.salary_max
    ) {
      setError('最低薪资不能大于最高薪资');
      return;
    }

    try {
      await onSave(formData);
    } catch (e) {
      setError(e instanceof Error ? e.message : '保存失败');
    }
  };

  const toggleCompanySize = (size: string) => {
    setFormData(prev => ({
      ...prev,
      company_sizes: prev.company_sizes.includes(size)
        ? prev.company_sizes.filter(s => s !== size)
        : [...prev.company_sizes, size],
    }));
  };

  return (
    <Card className="h-full flex flex-col">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Settings className="w-5 h-5" />
          投递配置
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4 flex-1">
        {error && (
          <div className="p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg text-sm text-red-600 dark:text-red-400 flex items-center gap-2">
            <AlertCircle className="w-4 h-4" />
            {error}
          </div>
        )}

        {/* 城市和岗位 */}
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-2">
            <Label>城市 *</Label>
            <Input
              value={formData.city}
              onChange={e => setFormData({ ...formData, city: e.target.value })}
              placeholder="北京"
            />
          </div>
          <div className="space-y-2">
            <Label>岗位关键词 *</Label>
            <Input
              value={formData.job_title}
              onChange={e =>
                setFormData({ ...formData, job_title: e.target.value })
              }
              placeholder="Python 后端"
            />
          </div>
        </div>

        {/* 薪资范围 */}
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-2">
            <Label>最低薪资 (K)</Label>
            <Input
              type="number"
              value={formData.salary_min ?? ''}
              onChange={e =>
                setFormData({
                  ...formData,
                  salary_min: e.target.value ? Number(e.target.value) : null,
                })
              }
              placeholder="20"
            />
          </div>
          <div className="space-y-2">
            <Label>最高薪资 (K)</Label>
            <Input
              type="number"
              value={formData.salary_max ?? ''}
              onChange={e =>
                setFormData({
                  ...formData,
                  salary_max: e.target.value ? Number(e.target.value) : null,
                })
              }
              placeholder="40"
            />
          </div>
        </div>

        {/* 经验要求 */}
        <div className="space-y-2">
          <Label>经验要求</Label>
          <Select
            value={formData.experience ?? ''}
            onValueChange={value =>
              setFormData({ ...formData, experience: value || null })
            }
          >
            <SelectTrigger>
              <SelectValue placeholder="不限" />
            </SelectTrigger>
            <SelectContent>
              {EXPERIENCE_OPTIONS.map(opt => (
                <SelectItem key={opt.value} value={opt.value}>
                  {opt.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        {/* 公司规模 */}
        <div className="space-y-2">
          <Label>公司规模</Label>
          <div className="flex flex-wrap gap-2">
            {COMPANY_SIZES.map(size => (
              <Button
                key={size}
                type="button"
                variant={
                  formData.company_sizes.includes(size) ? 'default' : 'outline'
                }
                size="sm"
                onClick={() => toggleCompanySize(size)}
              >
                {size}
              </Button>
            ))}
          </div>
        </div>

        {/* 简历摘要 */}
        <div className="space-y-2">
          <Label>简历摘要 *</Label>
          <Textarea
            value={formData.resume_summary}
            onChange={e =>
              setFormData({ ...formData, resume_summary: e.target.value })
            }
            placeholder="5年 Python 后端经验，熟悉 FastAPI、Django..."
            rows={4}
          />
          <p className="text-xs text-muted-foreground">
            用于 AI 分析职位匹配度
          </p>
        </div>

        {/* 匹配阈值 */}
        <div className="space-y-2">
          <Label>匹配度阈值: {formData.match_threshold}%</Label>
          <Slider
            value={[formData.match_threshold]}
            onValueChange={([value]) =>
              setFormData({ ...formData, match_threshold: value })
            }
            min={0}
            max={100}
            step={5}
          />
          <p className="text-xs text-muted-foreground">
            低于此阈值的职位将被跳过
          </p>
        </div>

        {/* 每日上限 */}
        <div className="space-y-2">
          <Label>每日投递上限</Label>
          <Input
            type="number"
            value={formData.daily_limit}
            onChange={e =>
              setFormData({
                ...formData,
                daily_limit: Math.max(1, Number(e.target.value) || 50),
              })
            }
            min={1}
            max={200}
          />
        </div>

        {/* 保存按钮 */}
        <Button onClick={handleSave} disabled={loading} className="w-full">
          <Save className="w-4 h-4 mr-2" />
          保存配置
        </Button>
      </CardContent>
    </Card>
  );
}
