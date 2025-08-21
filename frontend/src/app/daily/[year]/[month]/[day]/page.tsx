'use client';

import React, { useState, useEffect, use, useMemo } from 'react';
import { 
  Layout, 
  Card, 
  Row, 
  Col, 
  DatePicker,
  Typography,
  Spin,
  message,
  Statistic,
  Progress,
  Tag,
  Space,
  Button,
  Empty,
  Collapse,
  Table,
  Badge
} from 'antd';
import {
  TrophyOutlined,
  HeartOutlined,
  FireOutlined,
  ThunderboltOutlined,
  CalendarOutlined,
  HomeOutlined,
  LeftOutlined,
  RightOutlined
} from '@ant-design/icons';
import axios from 'axios';
import dayjs from 'dayjs';
import Link from 'next/link';
import { useRouter } from 'next/navigation';

const { Header, Content } = Layout;
const { Title, Text } = Typography;
const { Panel } = Collapse;

interface WorkoutSet {
  weight: number;
  reps: number;
  distance?: number;
  time?: string;
}

interface DetailedWorkout {
  exercise: string;
  category: string;
  sets: WorkoutSet[];
  total_sets: number;
  total_reps: number;
  max_weight: number;
}

interface DetailedWorkoutsData {
  date: string;
  workouts: DetailedWorkout[];
  total_exercises: number;
  total_sets: number;
}

interface FoodItem {
  name: string;
  calories: number;
  protein: number;
  carbs: number;
  fat: number;
  quantity: string;
}

interface MealData {
  meal_name: string;
  foods: FoodItem[];
  totals: {
    calories: number;
    protein: number;
    carbs: number;
    fat: number;
  };
}

interface DetailedMealsData {
  date: string;
  meals: MealData[];
  daily_totals: {
    calories: number;
    protein: number;
    carbs: number;
    fat: number;
  };
}

interface DailyData {
  date: string;
  weight?: {
    value: number;
    bmi: number;
  };
  activity?: {
    steps: number;
    calories: number;
    distance: number;
    active_minutes: number;
  };
  nutrition?: {
    calories: number;
    protein: number;
    carbs: number;
    fat: number;
  };
  workouts?: {
    categories: string[];
    total_exercises: number;
    total_reps: number;
    duration_estimate: number; // minutes
  };
  goals: {
    daily_calories: number;
    daily_protein: number;
    daily_carbs: number;
    daily_fat: number;
  };
}

interface DailyPageProps {
  params: Promise<{
    year: string;
    month: string;
    day: string;
  }>;
}

export default function DailyDashboard({ params }: DailyPageProps) {
  const router = useRouter();
  const [data, setData] = useState<DailyData | null>(null);
  const [loading, setLoading] = useState(true);
  const [detailedWorkouts, setDetailedWorkouts] = useState<DetailedWorkoutsData | null>(null);
  const [detailedMeals, setDetailedMeals] = useState<DetailedMealsData | null>(null);
  const [detailsLoading, setDetailsLoading] = useState<{ workouts: boolean; meals: boolean }>({ workouts: false, meals: false });

  // Unwrap params Promise using React.use()
  const { year, month, day } = use(params);
  
  // Parse date from URL parameters (memoize to avoid new instance each render)
  const selectedDate = useMemo(() => dayjs(`${year}-${month.padStart(2, '0')}-${day.padStart(2, '0')}`), [year, month, day]);

  const fetchDayData = async (date: dayjs.Dayjs) => {
    setLoading(true);
    try {
      const dateStr = date.format('YYYY-MM-DD');
      
      // Fetch data for the specific day
      const response = await axios.get(`http://localhost:8000/data/custom?start_date=${dateStr}&end_date=${dateStr}`);
      const dayData = response.data;
      
      // Process the data for the single day
      const dailyData: DailyData = {
        date: dateStr,
        goals: dayData.goals
      };
      
      // Weight data
      if (dayData.weight_data && dayData.weight_data.length > 0) {
        const weight = dayData.weight_data[0];
        dailyData.weight = {
          value: weight['Weight(kg)'],
          bmi: weight.BMI
        };
      }
      
      // Activity data
      if (dayData.activity_data && dayData.activity_data.length > 0) {
        const activity = dayData.activity_data[0];
        dailyData.activity = {
          steps: activity.TotalSteps || activity.Steps || 0,
          calories: activity.TotalCalories || activity.Calories || 0,
          distance: activity.TotalDistance || activity.Distance_km || 0,
          active_minutes: activity.ActiveMinutes || 0
        };
      }
      
      // Nutrition data
      if (dayData.nutrition_data && dayData.nutrition_data.length > 0) {
        const nutrition = dayData.nutrition_data[0];
        if (nutrition.Calories > 0) { // Only show if there's actual data
          dailyData.nutrition = {
            calories: nutrition.Calories,
            protein: nutrition.Protein,
            carbs: nutrition.Carbohydrates,
            fat: nutrition.Fat
          };
        }
      }
      
      // Workout data
      if (dayData.workout_data && dayData.workout_data.length > 0) {
        const workouts = dayData.workout_data;
        const categories = [...new Set(workouts.map((w: any) => w.Category))];
        const totalExercises = workouts.reduce((sum: number, w: any) => sum + w.ExerciseCount, 0);
        const totalReps = workouts.reduce((sum: number, w: any) => sum + w.TotalReps, 0);
        
        // Estimate workout duration (roughly 2 minutes per exercise on average)
        const durationEstimate = totalExercises * 2;
        
        dailyData.workouts = {
          categories,
          total_exercises: totalExercises,
          total_reps: totalReps,
          duration_estimate: durationEstimate
        };
      }
      
      setData(dailyData);
    } catch (error) {
      console.error('Error fetching daily data:', error);
      message.error('Failed to fetch daily data. Make sure the API server is running.');
    } finally {
      setLoading(false);
    }
  };

  const fetchDetailedWorkouts = async (date: string) => {
    setDetailsLoading(prev => ({ ...prev, workouts: true }));
    try {
      const response = await axios.get(`http://localhost:8000/detailed-workouts/${date}`);
      setDetailedWorkouts(response.data);
    } catch (error) {
      console.error('Error fetching detailed workouts:', error);
      message.error('Failed to fetch detailed workout data');
    } finally {
      setDetailsLoading(prev => ({ ...prev, workouts: false }));
    }
  };

  const fetchDetailedMeals = async (date: string) => {
    setDetailsLoading(prev => ({ ...prev, meals: true }));
    try {
      const response = await axios.get(`http://localhost:8000/detailed-meals/${date}`);
      setDetailedMeals(response.data);
    } catch (error) {
      console.error('Error fetching detailed meals:', error);
      message.error('Failed to fetch detailed meal data');
    } finally {
      setDetailsLoading(prev => ({ ...prev, meals: false }));
    }
  };

  const navigateToDate = (date: dayjs.Dayjs) => {
    const year = date.format('YYYY');
    const month = date.format('MM');
    const day = date.format('DD');
    router.push(`/daily/${year}/${month}/${day}`);
  };

  const handleDateChange = (date: dayjs.Dayjs | null) => {
    if (date) {
      navigateToDate(date);
    }
  };

  const goToPreviousDay = () => {
    const previousDay = selectedDate.subtract(1, 'day');
    navigateToDate(previousDay);
  };

  const goToNextDay = () => {
    const nextDay = selectedDate.add(1, 'day');
    navigateToDate(nextDay);
  };

  const canGoToNextDay = !selectedDate.isSame(dayjs(), 'day');

  const goToToday = () => {
    navigateToDate(dayjs());
  };

  useEffect(() => {
    fetchDayData(selectedDate);
    // Clear detailed data when date changes
    setDetailedWorkouts(null);
    setDetailedMeals(null);
    // Only depend on selectedDate, not year/month/day separately
  }, [selectedDate]);

  if (loading) {
    return (
      <Layout style={{ minHeight: '100vh' }}>
        <Content style={{ display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Spin size="large" />
        </Content>
      </Layout>
    );
  }

  const hasData = data && (data.weight || data.activity || data.nutrition || data.workouts);
  const isToday = selectedDate.isSame(dayjs(), 'day');

  return (
    <Layout style={{ minHeight: '100vh', backgroundColor: '#f5f5f5' }}>
      <Header style={{ backgroundColor: '#fff', padding: '0 24px', boxShadow: '0 2px 8px rgba(0,0,0,0.1)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', height: '100%' }}>
          <Space>
            <Link href="/">
              <Button icon={<HomeOutlined />} type="text">
                Main Dashboard
              </Button>
            </Link>
            <Title level={3} style={{ margin: 0, color: '#1890ff' }}>
              📅 Daily View
            </Title>
          </Space>
          
          <Space>
            <Button 
              icon={<LeftOutlined />} 
              onClick={goToPreviousDay}
              type="text"
            >
              Previous
            </Button>
            
            <DatePicker
              value={selectedDate}
              onChange={handleDateChange}
              format="MMMM D, YYYY"
              allowClear={false}
              suffixIcon={<CalendarOutlined />}
            />
            
            <Button 
              icon={<RightOutlined />} 
              onClick={goToNextDay}
              type="text"
              iconPosition="end"
              disabled={!canGoToNextDay}
            >
              Next
            </Button>
            
            {!isToday && (
              <Button 
                onClick={goToToday}
                type="primary"
                size="small"
              >
                Today
              </Button>
            )}
          </Space>
        </div>
      </Header>

      <Content style={{ padding: '24px', margin: 0 }}>
        {!hasData ? (
          <Card style={{ textAlign: 'center', marginTop: '50px' }}>
            <Empty
              description={
                <div>
                  <Text>No data available for {selectedDate.format('MMMM D, YYYY')}</Text>
                  <br />
                  <Text type="secondary">Try selecting a different date or update your data sources</Text>
                </div>
              }
            />
          </Card>
        ) : (
          <>
            {/* Date Header */}
            <Card style={{ marginBottom: '24px', textAlign: 'center' }}>
              <Title level={2} style={{ margin: 0, color: '#1890ff' }}>
                {selectedDate.format('dddd, MMMM D, YYYY')}
              </Title>
              <Space style={{ marginTop: '8px' }}>
                <Button 
                  icon={<LeftOutlined />} 
                  onClick={goToPreviousDay}
                  size="small"
                >
                  Previous Day
                </Button>
                <Button 
                  icon={<RightOutlined />} 
                  onClick={goToNextDay}
                  size="small"
                  iconPosition="end"
                  disabled={!canGoToNextDay}
                >
                  Next Day
                </Button>
                {!isToday && (
                  <Button onClick={goToToday} type="primary" size="small">
                    Go to Today
                  </Button>
                )}
              </Space>
            </Card>

            {/* Main Data Cards */}
            <Row gutter={[16, 16]} style={{ marginBottom: '24px' }}>
              {/* Weight Card */}
              {data.weight && (
                <Col xs={24} sm={12} md={6}>
                  <Card>
                    <Statistic
                      title="Weight"
                      value={data.weight.value}
                      suffix="kg"
                      prefix={<HeartOutlined />}
                      valueStyle={{ color: '#1890ff' }}
                    />
                    <div style={{ marginTop: 8, fontSize: '14px', color: '#666' }}>
                      BMI: {data.weight.bmi}
                    </div>
                  </Card>
                </Col>
              )}

              {/* Steps Card */}
              {data.activity && (
                <Col xs={24} sm={12} md={6}>
                  <Card>
                    <Statistic
                      title="Steps"
                      value={data.activity.steps}
                      prefix={<ThunderboltOutlined />}
                      valueStyle={{ color: '#52c41a' }}
                    />
                    <div style={{ marginTop: 8, fontSize: '14px', color: '#666' }}>
                      {data.activity.distance.toFixed(1)} km
                    </div>
                  </Card>
                </Col>
              )}

              {/* Activity Calories */}
              {data.activity && (
                <Col xs={24} sm={12} md={6}>
                  <Card>
                    <Statistic
                      title="Activity Calories"
                      value={Math.round(data.activity.calories)}
                      suffix="cal"
                      prefix={<FireOutlined />}
                      valueStyle={{ color: '#fa8c16' }}
                    />
                    <div style={{ marginTop: 8, fontSize: '14px', color: '#666' }}>
                      {data.activity.active_minutes} active min
                    </div>
                  </Card>
                </Col>
              )}

              {/* Workout Duration */}
              {data.workouts && (
                <Col xs={24} sm={12} md={6}>
                  <Card>
                    <Statistic
                      title="Workout Time"
                      value={data.workouts.duration_estimate}
                      suffix="min"
                      prefix={<TrophyOutlined />}
                      valueStyle={{ color: '#722ed1' }}
                    />
                    <div style={{ marginTop: 8, fontSize: '14px', color: '#666' }}>
                      {data.workouts.total_exercises} exercises
                    </div>
                  </Card>
                </Col>
              )}
            </Row>

            {/* Nutrition Section */}
            {data.nutrition && (
              <Card title="Nutrition Intake" style={{ marginBottom: '24px' }}>
                <Row gutter={[16, 16]}>
                  <Col xs={24} sm={12} md={6}>
                    <div style={{ textAlign: 'center' }}>
                      <Progress
                        type="circle"
                        percent={Math.round((data.nutrition.calories / data.goals.daily_calories) * 100)}
                        format={percent => `${Math.round(percent || 0)}%`}
                        strokeColor="#ff7300"
                        size={120}
                      />
                      <div style={{ marginTop: 12, fontWeight: 'bold', fontSize: '16px' }}>Calories</div>
                      <div style={{ color: '#666' }}>
                        {Math.round(data.nutrition.calories)} / {data.goals.daily_calories}
                      </div>
                    </div>
                  </Col>
                  <Col xs={24} sm={12} md={6}>
                    <div style={{ textAlign: 'center' }}>
                      <Progress
                        type="circle"
                        percent={Math.round((data.nutrition.protein / data.goals.daily_protein) * 100)}
                        format={percent => `${Math.round(percent || 0)}%`}
                        strokeColor="#8884d8"
                        size={120}
                      />
                      <div style={{ marginTop: 12, fontWeight: 'bold', fontSize: '16px' }}>Protein</div>
                      <div style={{ color: '#666' }}>
                        {Math.round(data.nutrition.protein)}g / {data.goals.daily_protein}g
                      </div>
                    </div>
                  </Col>
                  <Col xs={24} sm={12} md={6}>
                    <div style={{ textAlign: 'center' }}>
                      <Progress
                        type="circle"
                        percent={Math.round((data.nutrition.carbs / data.goals.daily_carbs) * 100)}
                        format={percent => `${Math.round(percent || 0)}%`}
                        strokeColor="#82ca9d"
                        size={120}
                      />
                      <div style={{ marginTop: 12, fontWeight: 'bold', fontSize: '16px' }}>Carbs</div>
                      <div style={{ color: '#666' }}>
                        {Math.round(data.nutrition.carbs)}g / {data.goals.daily_carbs}g
                      </div>
                    </div>
                  </Col>
                  <Col xs={24} sm={12} md={6}>
                    <div style={{ textAlign: 'center' }}>
                      <Progress
                        type="circle"
                        percent={Math.round((data.nutrition.fat / data.goals.daily_fat) * 100)}
                        format={percent => `${Math.round(percent || 0)}%`}
                        strokeColor="#ffc658"
                        size={120}
                      />
                      <div style={{ marginTop: 12, fontWeight: 'bold', fontSize: '16px' }}>Fat</div>
                      <div style={{ color: '#666' }}>
                        {Math.round(data.nutrition.fat)}g / {data.goals.daily_fat}g
                      </div>
                    </div>
                  </Col>
                </Row>
              </Card>
            )}

            {/* Workout Details */}
            {data.workouts && (
              <Card title="Workout Summary" style={{ marginBottom: '24px' }}>
                <Row gutter={[16, 16]} align="middle" style={{ marginBottom: '16px' }}>
                  <Col xs={24} md={8}>
                    <Statistic
                      title="Total Exercises"
                      value={data.workouts.total_exercises}
                      valueStyle={{ color: '#722ed1' }}
                    />
                  </Col>
                  <Col xs={24} md={8}>
                    <Statistic
                      title="Total Reps"
                      value={data.workouts.total_reps}
                      valueStyle={{ color: '#722ed1' }}
                    />
                  </Col>
                  <Col xs={24} md={8}>
                    <div>
                      <div style={{ fontSize: '14px', color: '#666', marginBottom: '8px' }}>
                        Muscle Groups:
                      </div>
                      <Space wrap>
                        {data.workouts.categories.map(category => (
                          <Tag key={category} color="purple">
                            {category}
                          </Tag>
                        ))}
                      </Space>
                    </div>
                  </Col>
                </Row>
                
                <Collapse
                  items={[
                    {
                      key: '1',
                      label: (
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                          <span>🏋️ Detailed Workout Breakdown</span>
                          {detailedWorkouts && (
                            <Badge count={detailedWorkouts.total_exercises} showZero style={{ marginRight: '8px' }}>
                              <span>Exercises</span>
                            </Badge>
                          )}
                        </div>
                      ),
                      children: (
                        <div>
                          {detailsLoading.workouts ? (
                            <div style={{ textAlign: 'center', padding: '20px' }}>
                              <Spin />
                            </div>
                          ) : detailedWorkouts ? (
                            <div>
                              {detailedWorkouts.workouts.map((workout, index) => (
                                <Card
                                  key={`${workout.exercise}-${index}`}
                                  size="small"
                                  title={
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                      <span>{workout.exercise}</span>
                                      <Tag color="blue">{workout.category}</Tag>
                                    </div>
                                  }
                                  style={{ marginBottom: '12px' }}
                                >
                                  <Row gutter={[16, 8]} style={{ marginBottom: '12px' }}>
                                    <Col xs={8}>
                                      <Statistic
                                        title="Sets"
                                        value={workout.total_sets}
                                        valueStyle={{ fontSize: '16px' }}
                                      />
                                    </Col>
                                    <Col xs={8}>
                                      <Statistic
                                        title="Total Reps"
                                        value={workout.total_reps}
                                        valueStyle={{ fontSize: '16px' }}
                                      />
                                    </Col>
                                    <Col xs={8}>
                                      <Statistic
                                        title="Max Weight"
                                        value={workout.max_weight}
                                        suffix="kg"
                                        valueStyle={{ fontSize: '16px' }}
                                      />
                                    </Col>
                                  </Row>
                                  
                                  <Table
                                    size="small"
                                    dataSource={workout.sets.map((set, setIndex) => ({
                                      key: setIndex,
                                      set: setIndex + 1,
                                      ...set
                                    }))}
                                    columns={[
                                      { title: 'Set', dataIndex: 'set', key: 'set', width: 50 },
                                      { 
                                        title: 'Weight (kg)', 
                                        dataIndex: 'weight', 
                                        key: 'weight',
                                        render: (value) => value > 0 ? value : '-'
                                      },
                                      { title: 'Reps', dataIndex: 'reps', key: 'reps' },
                                      { 
                                        title: 'Distance (m)', 
                                        dataIndex: 'distance', 
                                        key: 'distance',
                                        render: (value) => value ? value : '-'
                                      },
                                      { 
                                        title: 'Time', 
                                        dataIndex: 'time', 
                                        key: 'time',
                                        render: (value) => value || '-'
                                      }
                                    ]}
                                    pagination={false}
                                    bordered
                                  />
                                </Card>
                              ))}
                            </div>
                          ) : (
                            <Empty description="Click to load detailed workout data" />
                          )}
                        </div>
                      )
                    }
                  ]}
                  onChange={(key) => {
                    if (key.includes('1') && !detailedWorkouts && !detailsLoading.workouts) {
                      fetchDetailedWorkouts(data.date);
                    }
                  }}
                />
              </Card>
            )}

            {/* Nutrition Meals Details */}
            {data.nutrition && (
              <Card title="Meal Breakdown" style={{ marginBottom: '24px' }}>
                <Collapse
                  items={[
                    {
                      key: '1',
                      label: (
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                          <span>🍽️ Detailed Meal Information</span>
                          {detailedMeals && (
                            <Badge count={detailedMeals.meals.filter(m => m.totals.calories > 0).length} showZero style={{ marginRight: '8px' }}>
                              <span>Meals</span>
                            </Badge>
                          )}
                        </div>
                      ),
                      children: (
                        <div>
                          {detailsLoading.meals ? (
                            <div style={{ textAlign: 'center', padding: '20px' }}>
                              <Spin />
                            </div>
                          ) : detailedMeals ? (
                            <div>
                              {detailedMeals.meals.map((meal, index) => (
                                <Card
                                  key={`${meal.meal_name}-${index}`}
                                  size="small"
                                  title={
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                      <span>{meal.meal_name}</span>
                                      <Tag color="green">{Math.round(meal.totals.calories)} cal</Tag>
                                    </div>
                                  }
                                  style={{ marginBottom: '12px' }}
                                >
                                  {meal.foods.length > 0 ? (
                                    <>
                                      <Row gutter={[8, 4]} style={{ marginBottom: '12px' }}>
                                        <Col xs={6}>
                                          <Text strong>Calories: {Math.round(meal.totals.calories)}</Text>
                                        </Col>
                                        <Col xs={6}>
                                          <Text>Protein: {Math.round(meal.totals.protein)}g</Text>
                                        </Col>
                                        <Col xs={6}>
                                          <Text>Carbs: {Math.round(meal.totals.carbs)}g</Text>
                                        </Col>
                                        <Col xs={6}>
                                          <Text>Fat: {Math.round(meal.totals.fat)}g</Text>
                                        </Col>
                                      </Row>
                                      
                                      <Table
                                        size="small"
                                        dataSource={meal.foods.map((food, foodIndex) => ({
                                          key: foodIndex,
                                          ...food
                                        }))}
                                        columns={[
                                          { title: 'Food', dataIndex: 'name', key: 'name' },
                                          { title: 'Qty', dataIndex: 'quantity', key: 'quantity', width: 80 },
                                          { title: 'Cal', dataIndex: 'calories', key: 'calories', width: 60, render: (value) => Math.round(value) },
                                          { title: 'P', dataIndex: 'protein', key: 'protein', width: 50, render: (value) => Math.round(value) },
                                          { title: 'C', dataIndex: 'carbs', key: 'carbs', width: 50, render: (value) => Math.round(value) },
                                          { title: 'F', dataIndex: 'fat', key: 'fat', width: 50, render: (value) => Math.round(value) }
                                        ]}
                                        pagination={false}
                                        bordered
                                      />
                                    </>
                                  ) : (
                                    <Empty 
                                      image={Empty.PRESENTED_IMAGE_SIMPLE} 
                                      description={`No ${meal.meal_name.toLowerCase()} logged`} 
                                      style={{ margin: '12px 0' }}
                                    />
                                  )}
                                </Card>
                              ))}
                            </div>
                          ) : (
                            <Empty description="Click to load detailed meal data" />
                          )}
                        </div>
                      )
                    }
                  ]}
                  onChange={(key) => {
                    if (key.includes('1') && !detailedMeals && !detailsLoading.meals) {
                      fetchDetailedMeals(data.date);
                    }
                  }}
                />
              </Card>
            )}
          </>
        )}
      </Content>
    </Layout>
  );
}