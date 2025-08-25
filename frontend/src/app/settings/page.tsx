'use client';

import { useState } from 'react';
import { Card, Button, Select, Typography, Space, Alert, Tag, List, Modal } from 'antd';
import { SettingOutlined, SyncOutlined, CheckCircleOutlined, ExclamationCircleOutlined, InfoCircleOutlined, ThunderboltOutlined, ArrowLeftOutlined } from '@ant-design/icons';
import axios from 'axios';
import { useRouter } from 'next/navigation';

const { Title, Text } = Typography;
const { Option } = Select;

interface UpdateResult {
  success: boolean;
  source: string;
  message: string;
  details?: string;
  timestamp: string;
}

interface DataInfo {
  source: string;
  status: string;
  last_update: string;
  record_count: number;
  details?: string;
}

export default function SettingsPage() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [selectedSource, setSelectedSource] = useState<string>('all');
  const [updateResult, setUpdateResult] = useState<UpdateResult | null>(null);
  const [dataInfo, setDataInfo] = useState<DataInfo[]>([]);
  const [showDataInfo, setShowDataInfo] = useState(false);
  const [days, setDays] = useState<number>(7);

  const dataSources = [
    { value: 'all', label: '🔄 All Sources', description: 'Update all data sources simultaneously' },
    { value: 'garmin', label: 'Garmin Connect', description: 'Activity data, steps, calories, heart rate' },
    { value: 'myfitnesspal', label: 'MyFitnessPal', description: 'Nutrition data, calories, macros' },
    { value: 'fitindex', label: 'FitIndex', description: 'Weight and body composition data' },
    { value: 'fitnotes', label: 'FitNotes', description: 'Workout and exercise data' },
  ];

  const handleUpdateData = async () => {
    setLoading(true);
    setUpdateResult(null);

    try {
      const response = await axios.post('http://localhost:8000/update-data', {
        source: selectedSource,
        days: days,
        options: selectedSource === 'fitindex' ? { auto: true } : {}
      });

      setUpdateResult({
        success: response.data.success,
        source: selectedSource,
        message: response.data.message,
        details: response.data.details,
        timestamp: new Date().toISOString()
      });
    } catch (error: unknown) {
      const errorObj = error as { response?: { data?: { detail?: string; details?: string } }; message?: string };
      setUpdateResult({
        success: false,
        source: selectedSource,
        message: errorObj.response?.data?.detail || errorObj.message || 'Update failed',
        details: errorObj.response?.data?.details,
        timestamp: new Date().toISOString()
      });
    } finally {
      setLoading(false);
    }
  };

  const handleGetDataInfo = async () => {
    setLoading(true);
    try {
      const response = await axios.get('http://localhost:8000/data-info');
      setDataInfo(response.data.data_sources);
      setShowDataInfo(true);
    } catch (error) {
      console.error('Failed to get data info:', error);
    } finally {
      setLoading(false);
    }
  };

  const getSourceIcon = (source: string) => {
    const icons = {
      all: '🔄',
      garmin: '⌚',
      myfitnesspal: '🍎',
      fitindex: '⚖️',
      fitnotes: '💪'
    };
    return icons[source as keyof typeof icons] || '📊';
  };

  const getStatusColor = (status: string) => {
    switch (status.toLowerCase()) {
      case 'up to date': return 'green';
      case 'needs update': return 'orange';
      case 'error': return 'red';
      case 'no data': return 'default';
      default: return 'blue';
    }
  };

  return (
    <div style={{ padding: '24px', maxWidth: '800px', margin: '0 auto' }}>
      <Space style={{ marginBottom: '16px' }}>
        <Button 
          icon={<ArrowLeftOutlined />} 
          onClick={() => router.back()}
          type="text"
        >
          Back
        </Button>
      </Space>
      
      <Title level={2}>
        <SettingOutlined /> Settings
      </Title>

      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        {/* Data Update Section */}
        <Card 
          title="Data Update" 
          extra={<Button icon={<InfoCircleOutlined />} onClick={handleGetDataInfo}>Check Data Status</Button>}
        >
          {selectedSource === 'all' && (
            <Alert
              message="Update All Sources"
              description="This will update all data sources (Garmin, MyFitnessPal, FitIndex, and FitNotes) sequentially. This may take several minutes to complete."
              type="info"
              icon={<ThunderboltOutlined />}
              style={{ marginBottom: '16px' }}
              showIcon
            />
          )}
          <Space direction="vertical" size="middle" style={{ width: '100%' }}>
            <div>
              <Text strong>Data Source:</Text>
              <Select
                value={selectedSource}
                onChange={setSelectedSource}
                style={{ width: '100%', marginTop: 8 }}
                placeholder="Select data source"
              >
                {dataSources.map(source => (
                  <Option key={source.value} value={source.value}>
                    <Space>
                      <span>{getSourceIcon(source.value)}</span>
                      <span>{source.label}</span>
                    </Space>
                  </Option>
                ))}
              </Select>
              <Text type="secondary" style={{ fontSize: '12px', display: 'block', marginTop: 4 }}>
                {dataSources.find(s => s.value === selectedSource)?.description}
              </Text>
            </div>

            <div>
              <Text strong>Number of Days:</Text>
              <Select
                value={days}
                onChange={setDays}
                style={{ width: '100%', marginTop: 8 }}
              >
                <Option value={3}>3 days</Option>
                <Option value={7}>7 days</Option>
                <Option value={14}>14 days</Option>
                <Option value={30}>30 days</Option>
                <Option value={90}>90 days</Option>
              </Select>
            </div>

            <Button
              type="primary"
              icon={<SyncOutlined />}
              onClick={handleUpdateData}
              loading={loading}
              style={{ width: '100%' }}
            >
              {loading 
                ? (selectedSource === 'all' ? 'Updating All Sources...' : 'Updating Data...') 
                : (selectedSource === 'all' ? 'Update All Sources' : 'Update Data')
              }
            </Button>
          </Space>
        </Card>

        {/* Update Result */}
        {updateResult && (
          <Card>
            <Alert
              message={`${updateResult.source.toUpperCase()} Update ${updateResult.success ? 'Successful' : 'Failed'}`}
              description={
                <Space direction="vertical" size="small">
                  <Text>{updateResult.message}</Text>
                  {updateResult.details && (
                    <Text type="secondary" style={{ fontSize: '12px', fontFamily: 'monospace' }}>
                      {updateResult.details}
                    </Text>
                  )}
                  <Text type="secondary" style={{ fontSize: '12px' }}>
                    {new Date(updateResult.timestamp).toLocaleString()}
                  </Text>
                </Space>
              }
              type={updateResult.success ? 'success' : 'error'}
              icon={updateResult.success ? <CheckCircleOutlined /> : <ExclamationCircleOutlined />}
              showIcon
            />
          </Card>
        )}
      </Space>

      {/* Data Status Modal */}
      <Modal
        title="Data Status"
        open={showDataInfo}
        onCancel={() => setShowDataInfo(false)}
        footer={[
          <Button key="close" onClick={() => setShowDataInfo(false)}>
            Close
          </Button>
        ]}
        width={700}
      >
        <List
          dataSource={dataInfo}
          renderItem={(item) => (
            <List.Item>
              <List.Item.Meta
                avatar={<span style={{ fontSize: '24px' }}>{getSourceIcon(item.source)}</span>}
                title={
                  <Space>
                    <Text strong>{dataSources.find(s => s.value === item.source)?.label || item.source}</Text>
                    <Tag color={getStatusColor(item.status)}>{item.status}</Tag>
                  </Space>
                }
                description={
                  <Space direction="vertical" size="small">
                    <Text>Records: {item.record_count.toLocaleString()}</Text>
                    <Text type="secondary">Last Update: {item.last_update}</Text>
                    {item.details && (
                      <Text type="secondary" style={{ fontSize: '12px' }}>
                        {item.details}
                      </Text>
                    )}
                  </Space>
                }
              />
            </List.Item>
          )}
        />
      </Modal>
    </div>
  );
}