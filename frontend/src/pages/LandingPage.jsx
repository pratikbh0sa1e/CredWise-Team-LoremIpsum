import React from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Brain, Shield, Users, TrendingUp, Calculator, CheckCircle, BarChart3, Lightbulb, Star } from 'lucide-react'
import { Button } from '../components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card'

const features = [
  {
    icon: Brain,
    title: 'Explainable AI Decisions',
    description: 'Get clear, human-readable explanations for every loan decision. No black boxes, just transparent reasoning.',
    color: 'bg-blue-50 text-blue-600'
  },
  {
    icon: Calculator,
    title: 'Smart EMI Calculator',
    description: 'Calculate EMIs for personal, education, and home loans with interactive sliders and real-time updates.',
    color: 'bg-green-50 text-green-600'
  },
  {
    icon: TrendingUp,
    title: 'What-If Simulator',
    description: 'Visualize how changes in income, expenses, or loan terms affect your eligibility and EMI.',
    color: 'bg-purple-50 text-purple-600'
  },
  {
    icon: BarChart3,
    title: 'Credit Score Tracking',
    description: 'Monitor your credit health with trend analysis and personalized improvement recommendations.',
    color: 'bg-orange-50 text-orange-600'
  },
  {
    icon: CheckCircle,
    title: 'Eligibility Checker',
    description: 'Instant loan eligibility assessment with detailed reasons and actionable suggestions.',
    color: 'bg-teal-50 text-teal-600'
  },
  {
    icon: Shield,
    title: 'Ethical & Transparent',
    description: 'Built with fairness in mind, promoting financial inclusion and reducing bias in credit decisions.',
    color: 'bg-red-50 text-red-600'
  }
]

const testimonials = [
  {
    name: 'Priya Sharma',
    role: 'First-time Home Buyer',
    content: 'CreditCoach AI helped me understand exactly what I needed to improve my credit score. The explanations were so clear!',
    rating: 5
  },
  {
    name: 'Rajesh Kumar',
    role: 'Small Business Owner',
    content: 'The What-If simulator showed me how reducing my expenses could improve my loan eligibility. Game changer!',
    rating: 5
  },
  {
    name: 'Anita Patel',
    role: 'Recent Graduate',
    content: 'As someone new to credit, this platform made everything so easy to understand. No confusing jargon!',
    rating: 5
  }
]

export default function LandingPage() {
  return (
    <div className="flex flex-col">
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-br from-teal-50 to-stone-100 py-24 sm:py-32">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <div className="mb-8 flex justify-center">
              <div className="relative rounded-full px-3 py-1 text-sm leading-6 text-stone-600 ring-1 ring-stone-900/10 hover:ring-stone-900/20">
                Empowering financial decisions with AI transparency.{' '}
                <Link to="/dashboard" className="font-semibold text-primary">
                  <span className="absolute inset-0" aria-hidden="true" />
                  Get started <span aria-hidden="true">&rarr;</span>
                </Link>
              </div>
            </div>
            <h1 className="text-4xl font-heading font-bold tracking-tight text-stone-900 sm:text-6xl">
              Your AI-Powered{' '}
              <span className="text-primary">Credit Coach</span>
            </h1>
            <p className="mt-6 text-lg leading-8 text-stone-600">
              Make informed financial decisions with explainable AI. Understand your credit health, 
              explore loan options, and get personalized guidance—all with complete transparency.
            </p>
            <div className="mt-10 flex items-center justify-center gap-x-6">
              <Link to="/dashboard">
                <Button size="lg" className="flex items-center space-x-2">
                  <span>Start Your Journey</span>
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to="/emi-calculator">
                <Button variant="outline" size="lg">
                  Try EMI Calculator
                </Button>
              </Link>
            </div>
          </div>
        </div>
        
        {/* Background decoration */}
        <div className="absolute inset-x-0 top-[calc(100%-13rem)] -z-10 transform-gpu overflow-hidden blur-3xl sm:top-[calc(100%-30rem)]">
          <div className="relative left-[calc(50%+3rem)] aspect-[1155/678] w-[36.125rem] -translate-x-1/2 bg-gradient-to-tr from-primary to-secondary opacity-20 sm:left-[calc(50%+36rem)] sm:w-[72.1875rem]" />
        </div>
      </section>

      {/* Features Section */}
      <section className="py-24 sm:py-32">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-heading font-bold tracking-tight text-stone-900 sm:text-4xl">
              Everything you need for smart credit decisions
            </h2>
            <p className="mt-4 text-lg leading-8 text-stone-600">
              Our platform combines AI intelligence with human-friendly explanations to guide your financial journey.
            </p>
          </div>
          
          <div className="mx-auto mt-16 max-w-2xl sm:mt-20 lg:mt-24 lg:max-w-none">
            <dl className="grid max-w-xl grid-cols-1 gap-x-8 gap-y-16 lg:max-w-none lg:grid-cols-3">
              {features.map((feature) => {
                const Icon = feature.icon
                return (
                  <div key={feature.title} className="flex flex-col">
                    <dt className="flex items-center gap-x-3 text-base font-semibold leading-7 text-stone-900">
                      <div className={`flex h-10 w-10 items-center justify-center rounded-lg ${feature.color}`}>
                        <Icon className="h-5 w-5" />
                      </div>
                      {feature.title}
                    </dt>
                    <dd className="mt-4 flex flex-auto flex-col text-base leading-7 text-stone-600">
                      <p className="flex-auto">{feature.description}</p>
                    </dd>
                  </div>
                )
              })}
            </dl>
          </div>
        </div>
      </section>

      {/* How It Works Section */}
      <section className="bg-stone-50 py-24 sm:py-32">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-heading font-bold tracking-tight text-stone-900 sm:text-4xl">
              How CreditCoach AI Works
            </h2>
            <p className="mt-4 text-lg leading-8 text-stone-600">
              Simple steps to understand and improve your credit health
            </p>
          </div>
          
          <div className="mx-auto mt-16 max-w-2xl sm:mt-20 lg:mt-24 lg:max-w-none">
            <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
              <Card className="text-center">
                <CardHeader>
                  <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-primary/10">
                    <Users className="h-8 w-8 text-primary" />
                  </div>
                  <CardTitle>1. Create Your Profile</CardTitle>
                </CardHeader>
                <CardContent>
                  <CardDescription>
                    Share your financial information securely. We use simulated data to protect your privacy 
                    while providing realistic insights.
                  </CardDescription>
                </CardContent>
              </Card>
              
              <Card className="text-center">
                <CardHeader>
                  <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-primary/10">
                    <Lightbulb className="h-8 w-8 text-primary" />
                  </div>
                  <CardTitle>2. Get AI Analysis</CardTitle>
                </CardHeader>
                <CardContent>
                  <CardDescription>
                    Our explainable AI analyzes your profile and provides clear, understandable reasons 
                    for loan decisions and credit recommendations.
                  </CardDescription>
                </CardContent>
              </Card>
              
              <Card className="text-center">
                <CardHeader>
                  <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-primary/10">
                    <TrendingUp className="h-8 w-8 text-primary" />
                  </div>
                  <CardTitle>3. Improve & Track</CardTitle>
                </CardHeader>
                <CardContent>
                  <CardDescription>
                    Follow personalized recommendations, simulate different scenarios, and track your 
                    progress toward better credit health.
                  </CardDescription>
                </CardContent>
              </Card>
            </div>
          </div>
        </div>
      </section>

      {/* Testimonials Section */}
      <section className="py-24 sm:py-32">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-heading font-bold tracking-tight text-stone-900 sm:text-4xl">
              Trusted by thousands of users
            </h2>
            <p className="mt-4 text-lg leading-8 text-stone-600">
              See how CreditCoach AI has helped people make better financial decisions
            </p>
          </div>
          
          <div className="mx-auto mt-16 grid max-w-2xl grid-cols-1 gap-8 lg:mx-0 lg:max-w-none lg:grid-cols-3">
            {testimonials.map((testimonial, index) => (
              <Card key={index}>
                <CardHeader>
                  <div className="flex items-center space-x-1">
                    {[...Array(testimonial.rating)].map((_, i) => (
                      <Star key={i} className="h-4 w-4 fill-yellow-400 text-yellow-400" />
                    ))}
                  </div>
                </CardHeader>
                <CardContent>
                  <blockquote className="text-stone-600 mb-4">
                    "{testimonial.content}"
                  </blockquote>
                  <div>
                    <div className="font-semibold text-stone-900">{testimonial.name}</div>
                    <div className="text-sm text-stone-500">{testimonial.role}</div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="bg-primary py-24 sm:py-32">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-heading font-bold tracking-tight text-white sm:text-4xl">
              Ready to take control of your credit health?
            </h2>
            <p className="mx-auto mt-6 max-w-xl text-lg leading-8 text-teal-100">
              Join thousands of users who have improved their financial understanding with CreditCoach AI. 
              Start your journey today—it's free and takes less than 5 minutes.
            </p>
            <div className="mt-10 flex items-center justify-center gap-x-6">
              <Link to="/profile-setup">
                <Button size="lg" variant="secondary" className="flex items-center space-x-2">
                  <span>Get Started Now</span>
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to="/dashboard" className="text-sm font-semibold leading-6 text-white hover:text-teal-100">
                View Dashboard <span aria-hidden="true">→</span>
              </Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
