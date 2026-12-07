import { Code2, Eye, FileText, Headphones } from 'lucide-react';

export const topics = [
  'Linear Regression',
  'Logistic Regression',
  'Decision Trees',
  'Random Forest',
  'K-Means Clustering',
  'Neural Networks',
  'Model Evaluation'
];

export const flow =
  'flowchart TD\nA[Collect data]-->B[Preprocess]\nB-->C[Split dataset]\nC-->D[Train model]\nD-->E[Evaluate]\nE-->F{Good performance?}\nF-- Yes -->G[Deploy]\nF-- No -->H[Tune model]\nH-->D';

export const INITIAL_WELCOME_MSG = {
  role: 'assistant',
  content:
    'Welcome to **LearnML**! Ask me about any Machine Learning concept. I can explain theory, generate Python examples, and help you practise.'
};

export const FEATURED_PATHS = [
  {
    id: 'core-supervised',
    title: 'Supervised ML Foundations',
    subtitle: 'Master regression, classification, and tree ensembles step by step.',
    topics: ['Linear Regression', 'Logistic Regression', 'Decision Trees', 'Random Forest'],
    tone: 'lavender',
    duration: '~45 min'
  },
  {
    id: 'deep-eval',
    title: 'Unsupervised, Neural & Evaluation',
    subtitle: 'Cluster unlabeled data, build neural layers, and validate generalization.',
    topics: ['K-Means Clustering', 'Neural Networks', 'Model Evaluation'],
    tone: 'sage',
    duration: '~40 min'
  }
];

export const TOPIC_CONTENT = {
  'Linear Regression': {
    stage: 'Stage 1 · Foundations',
    category: 'Supervised',
    difficulty: 'Beginner',
    duration: '12 min',
    tone: 'lavender',
    prereqs: [],
    summary: 'Predict continuous numbers by fitting a weighted linear relationship.',
    text: {
      overview:
        'Linear Regression models a continuous target variable y as a linear combination of input features x plus an intercept term. During training, the model minimizes Mean Squared Error (MSE) between predictions and true targets.',
      analogy:
        'Think of adjusting a straight ruler over scattered dots on graph paper until the vertical distance from all dots to the ruler edge is as small as possible.',
      formula: 'y_hat = w * x + b   |   MSE = (1/n) * sum((y_i - y_hat_i)^2)',
      keyPoints: [
        'Slope (w) controls how much the prediction changes per unit increase in x.',
        'Intercept (b) shifts the line up or down when x = 0.',
        'Can be solved analytically with Normal Equation / OLS or iteratively via Gradient Descent.'
      ],
      pitfalls: 'Sensitive to outliers and assumes an approximately linear relationship between features and target.'
    },
    code: {
      title: 'Linear Regression with scikit-learn',
      snippet: `import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, r2_score

# Study hours (X) vs quiz score (y)
X = np.array([[1], [2], [3], [4], [5], [6]])
y = np.array([52, 58, 65, 72, 79, 86])

model = LinearRegression()
model.fit(X, y)

preds = model.predict(X)
print(f"Slope (w): {model.coef_[0]:.2f}")
print(f"Intercept (b): {model.intercept_:.2f}")
print(f"MSE: {mean_squared_error(y, preds):.2f}")
print(f"R2 Score: {r2_score(y, preds):.4f}")
print(f"Predicted score for 7 hrs: {model.predict([[7]])[0]:.1f}")`,
      demoOutput: `Slope (w): 6.83
Intercept (b): 44.80
MSE: 0.14
R2 Score: 0.9990
Predicted score for 7 hrs: 92.6`
    },
    visual: {
      caption: 'Forward prediction & gradient descent update loop for Linear Regression.',
      diagram:
        'flowchart LR\nX[Input Feature x]-->M["Compute y_hat = w*x + b"]\nM-->L["Measure MSE Loss"]\nL-->G["Compute Gradients dL/dw, dL/db"]\nG-->U["Update w and b"]\nU-->M',
      mentalModel: [
        'Inputs flow through weights and bias to produce a line.',
        'Residuals (vertical gaps) determine how wrong the line currently is.',
        'Gradient descent nudges w and b downhill until MSE stabilizes.'
      ]
    },
    audio: {
      durationLabel: '~45 sec narrated summary',
      script:
        'Linear Regression is one of the simplest yet most important algorithms in Machine Learning. It predicts a continuous number, like a house price or test score, by fitting a straight line through data points. The line is controlled by two numbers: the slope w and the intercept b. To find the best line, the algorithm measures the average squared vertical distance from each point to the line, called Mean Squared Error, and adjusts w and b to make that error as small as possible.'
    }
  },
  'Logistic Regression': {
    stage: 'Stage 1 · Foundations',
    category: 'Supervised',
    difficulty: 'Beginner',
    duration: '12 min',
    tone: 'blue',
    prereqs: ['Linear Regression'],
    summary: 'Estimate class probabilities for binary or multiclass classification.',
    text: {
      overview:
        'Despite its name, Logistic Regression is a classification algorithm. It takes a linear score z = w*x + b and passes it through the sigmoid function to squash outputs into probabilities between 0 and 1.',
      analogy:
        'Imagine a dimmer switch that smoothly converts any raw score into a confidence percentage from 0% to 100%, then uses a 50% threshold to decide Yes or No.',
      formula: 'p = 1 / (1 + e^(-(w*x + b)))   |   Log-Loss = -[y*log(p) + (1-y)*log(1-p)]',
      keyPoints: [
        'Outputs calibrated probabilities rather than unbounded numbers.',
        'Trained by minimizing Binary Cross-Entropy (Log-Loss).',
        'Decision boundary is linear in the feature space.'
      ],
      pitfalls: 'Cannot directly separate non-linear patterns like concentric circles without feature engineering.'
    },
    code: {
      title: 'Binary Classification with Logistic Regression',
      snippet: `import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

# Hours studied -> Passed exam (0 or 1)
X = np.array([[0.5], [1.2], [2.0], [3.1], [4.0], [5.2]])
y = np.array([0, 0, 0, 1, 1, 1])

clf = LogisticRegression()
clf.fit(X, y)

probs = clf.predict_proba([[2.5], [4.5]])[:, 1]
preds = clf.predict(X)
print("Accuracy:", accuracy_score(y, preds))
print("Pass prob (2.5h, 4.5h):", np.round(probs, 3))`,
      demoOutput: `Accuracy: 1.0
Pass prob (2.5h, 4.5h): [0.478 0.916]`
    },
    visual: {
      caption: 'Linear score mapped through Sigmoid activation into class decision.',
      diagram:
        'flowchart LR\nA[Features x]-->B["Linear Score z = w*x + b"]\nB-->C["Sigmoid p = 1/(1+e^-z)"]\nC-->D{"p >= 0.5?"}\nD-- Yes -->E[Class 1]\nD-- No -->F[Class 0]',
      mentalModel: [
        'First compute a weighted sum just like Linear Regression.',
        'Sigmoid bends extreme positive/negative scores smoothly toward 1 and 0.',
        'Thresholding probability turns confidence into a discrete class label.'
      ]
    },
    audio: {
      durationLabel: '~45 sec narrated summary',
      script:
        'Logistic Regression solves classification problems, such as predicting whether an email is spam or not spam. First, it computes a weighted linear score, just like Linear Regression. Then it passes that score through an S-shaped curve called the sigmoid function, turning any number into a probability between zero and one. Instead of squared error, Logistic Regression minimizes log-loss so confident wrong predictions are strongly penalized.'
    }
  },
  'Decision Trees': {
    stage: 'Stage 2 · Tree-Based Models',
    category: 'Tree Models',
    difficulty: 'Intermediate',
    duration: '15 min',
    tone: 'sage',
    prereqs: ['Logistic Regression'],
    summary: 'Make interpretable predictions via recursive if-else feature splits.',
    text: {
      overview:
        'Decision Trees split data step by step using threshold questions on features (for example, "Is age > 30?"). Each split aims to make the resulting groups as pure as possible using metrics like Gini impurity or Entropy.',
      analogy:
        'Like playing a structured game of 20 Questions where each question narrows down the possibilities as quickly as possible.',
      formula: 'Gini(S) = 1 - sum(p_k^2)   |   Info Gain = H(parent) - weighted_avg(H(children))',
      keyPoints: [
        'Handles non-linear relationships and mixed feature scales without normalization.',
        'Highly interpretable: you can trace every prediction along a root-to-leaf path.',
        'Deep unconstrained trees easily overfit training noise.'
      ],
      pitfalls: 'Small changes in training data can produce very different tree splits unless depth or leaf size is constrained.'
    },
    code: {
      title: 'Decision Tree Classifier with max_depth control',
      snippet: `from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

X, y = load_iris(return_X_y=True)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=42)

tree = DecisionTreeClassifier(max_depth=3, random_state=42)
tree.fit(X_tr, y_tr)

print("Train accuracy:", round(tree.score(X_tr, y_tr), 3))
print("Test accuracy:", round(tree.score(X_te, y_te), 3))
print("Feature importances:", tree.feature_importances_.round(3))`,
      demoOutput: `Train accuracy: 0.955
Test accuracy: 1.0
Feature importances: [0.    0.    0.415 0.585]`
    },
    visual: {
      caption: 'Hierarchical feature splitting from root node down to leaf predictions.',
      diagram:
        'flowchart TD\nR["Petal length <= 2.45?"]-- Yes -->L1["Leaf: Setosa"]\nR-- No -->N1["Petal width <= 1.75?"]\nN1-- Yes -->L2["Leaf: Versicolor"]\nN1-- No -->L3["Leaf: Virginica"]',
      mentalModel: [
        'Root node tests the single most informative feature split.',
        'Branches partition the dataset into purer subsets.',
        'Hyperparameters like max_depth act as guardrails against overfitting.'
      ]
    },
    audio: {
      durationLabel: '~45 sec narrated summary',
      script:
        'Decision Trees learn a flowchart of simple yes-or-no questions about your features. At each step, the algorithm chooses the split that best separates the classes, measured by Gini impurity or entropy. Trees are easy to interpret and do not require feature scaling. However, if a tree grows too deep, it memorizes training noise, so we prune it by limiting maximum depth or minimum samples per leaf.'
    }
  },
  'Random Forest': {
    stage: 'Stage 2 · Tree-Based Models',
    category: 'Tree Models',
    difficulty: 'Intermediate',
    duration: '14 min',
    tone: 'peach',
    prereqs: ['Decision Trees'],
    summary: 'Combine many diverse trees via bagging to reduce variance and boost accuracy.',
    text: {
      overview:
        'A Random Forest builds an ensemble of many Decision Trees, each trained on a bootstrap sample of the data and considering only a random subset of features at each split. Averaging or voting across trees dramatically reduces overfitting.',
      analogy:
        'Instead of relying on one person to estimate a jar of jellybeans, you ask 100 independent observers with slightly different viewpoints and take their consensus.',
      formula: 'y_hat = majority_vote(T_1(x), ..., T_B(x))  or  (1/B) * sum(T_b(x))',
      keyPoints: [
        'Uses bagging (bootstrap aggregating) + random feature subsampling.',
        'Far lower variance and stronger generalization than a single Decision Tree.',
        'Provides built-in feature importance rankings and out-of-bag error estimates.'
      ],
      pitfalls: 'Less interpretable than a single tree and slower for real-time inference when using hundreds of deep trees.'
    },
    code: {
      title: 'Random Forest Ensemble Example',
      snippet: `from sklearn.datasets import load_wine
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier

X, y = load_wine(return_X_y=True)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=7)

rf = RandomForestClassifier(n_estimators=100, max_features="sqrt", random_state=7)
rf.fit(X_tr, y_tr)

print("Trees in forest:", len(rf.estimators_))
print("Test accuracy:", round(rf.score(X_te, y_te), 4))`,
      demoOutput: `Trees in forest: 100
Test accuracy: 0.9778`
    },
    visual: {
      caption: 'Bootstrap sampling feeds independent trees whose votes are aggregated.',
      diagram:
        'flowchart LR\nD[Training Data]-->B1[Bootstrap Sample 1]-->T1[Tree 1]\nD-->B2[Bootstrap Sample 2]-->T2[Tree 2]\nD-->B3[Bootstrap Sample N]-->TN[Tree N]\nT1-->V[Majority Vote / Average]\nT2-->V\nTN-->V',
      mentalModel: [
        'Each tree sees a slightly different slice of rows and columns.',
        'Individual trees may overfit differently, so their errors cancel out.',
        'Combining them yields a stable, high-performing ensemble.'
      ]
    },
    audio: {
      durationLabel: '~45 sec narrated summary',
      script:
        'A Random Forest fixes the main weakness of a single Decision Tree: overfitting. It trains dozens or hundreds of trees on different random bootstrap samples of your dataset, and at each split it only lets a tree look at a random subset of features. Because the trees are diverse, their individual mistakes average out when they vote on the final prediction.'
    }
  },
  'K-Means Clustering': {
    stage: 'Stage 3 · Unsupervised & Deep Learning',
    category: 'Unsupervised',
    difficulty: 'Intermediate',
    duration: '13 min',
    tone: 'blue',
    prereqs: ['Linear Regression'],
    summary: 'Discover natural groups in unlabeled data by iteratively updating centroids.',
    text: {
      overview:
        'K-Means is an unsupervised learning algorithm that partitions unlabeled points into K clusters. It alternates between assigning each point to its nearest centroid and recomputing centroids as the mean of assigned points.',
      analogy:
        'Imagine placing K coffee shops in a city, assigning every resident to their closest shop, then moving each shop to the center of its customers until locations stop shifting.',
      formula: 'J = sum_{k=1..K} sum_{x_i in C_k} ||x_i - mu_k||^2',
      keyPoints: [
        'Requires specifying K (number of clusters) beforehand; use the Elbow method or Silhouette score.',
        'Feature scaling (StandardScaler) is critical because K-Means uses Euclidean distance.',
        'Converges to local optima, so libraries run multiple random initializations (k-means++).'
      ],
      pitfalls: 'Struggles with elongated, non-spherical clusters or clusters of widely varying densities.'
    },
    code: {
      title: 'K-Means Clustering with Feature Scaling',
      snippet: `import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

X = np.array([[1, 2], [1.5, 1.8], [5, 8], [8, 8], [1, 0.6], [9, 11]])
scaled = StandardScaler().fit_transform(X)

kmeans = KMeans(n_clusters=2, n_init="auto", random_state=42)
labels = kmeans.fit_predict(scaled)

print("Cluster labels:", labels.tolist())
print("Inertia (WCSS):", round(kmeans.inertia_, 3))`,
      demoOutput: `Cluster labels: [1, 1, 0, 0, 1, 0]
Inertia (WCSS): 1.482`
    },
    visual: {
      caption: 'Iterative expectation-maximization loop of K-Means clustering.',
      diagram:
        'flowchart LR\nI[Choose K initial centroids]-->A[Assign each point to nearest centroid]\nA-->U[Recompute centroid means]\nU-->C{Centroids moved?}\nC-- Yes -->A\nC-- No -->Done[Final Clusters]',
      mentalModel: [
        'Start with K candidate center points.',
        'Repeat: assign to closest center, then recenter each cluster.',
        'Stop when cluster assignments stabilize.'
      ]
    },
    audio: {
      durationLabel: '~45 sec narrated summary',
      script:
        'K-Means Clustering finds hidden groupings in data without any target labels. You pick K, the number of clusters you want. The algorithm places K center points, assigns every data point to the nearest center, and then moves each center to the average position of its assigned points. It repeats those two steps until the centers stop moving.'
    }
  },
  'Neural Networks': {
    stage: 'Stage 3 · Unsupervised & Deep Learning',
    category: 'Deep Learning',
    difficulty: 'Advanced',
    duration: '18 min',
    tone: 'lavender',
    prereqs: ['Logistic Regression'],
    summary: 'Learn hierarchical representations using layered weights, activations, and backprop.',
    text: {
      overview:
        'Artificial Neural Networks stack layers of interconnected neurons. Each neuron applies a linear transformation followed by a non-linear activation (like ReLU). Backpropagation computes gradients across all layers so an optimizer can minimize loss.',
      analogy:
        'Like an assembly line of specialists: early layers spot simple edges or patterns, middle layers combine them into shapes, and the final layer makes the decision.',
      formula: 'h = ReLU(W_1*x + b_1)   |   theta <- theta - lr * grad_theta(Loss)',
      keyPoints: [
        'Non-linear activations (ReLU, GELU, Sigmoid) allow networks to approximate complex functions.',
        'Backpropagation applies the chain rule efficiently from output loss back to early weights.',
        'Regularization (Dropout, weight decay, early stopping) prevents memorization.'
      ],
      pitfalls: 'Requires careful learning-rate tuning, feature normalization, and more data than classical models.'
    },
    code: {
      title: 'Mini 2-Layer Neural Network Forward Pass (NumPy)',
      snippet: `import numpy as np

def relu(z):
    return np.maximum(0, z)

def sigmoid(z):
    return 1 / (1 + np.exp(-z))

x = np.array([[0.8, -0.4]])
W1 = np.array([[0.5, -0.3, 0.9], [0.2, 0.7, -0.6]])
b1 = np.array([[0.1, 0.0, -0.1]])
W2 = np.array([[0.6], [-0.5], [0.8]])
b2 = np.array([[0.05]])

hidden = relu(x @ W1 + b1)
output = sigmoid(hidden @ W2 + b2)
print("Hidden activations:", np.round(hidden, 3))
print("Output probability:", round(float(output[0, 0]), 4))`,
      demoOutput: `Hidden activations: [[0.42 0.   0.86]]
Output probability: 0.7291`
    },
    visual: {
      caption: 'Forward pass and backpropagation cycle in a neural network.',
      diagram:
        'flowchart LR\nX[Input Layer]-->H["Hidden Layer + ReLU"]\nH-->O["Output Layer"]\nO-->L["Compute Loss"]\nL-->BP["Backpropagation (Chain Rule)"]\nBP-->W["Optimizer Updates Weights"]',
      mentalModel: [
        'Forward pass transforms inputs layer by layer into a prediction.',
        'Loss compares prediction against the true label.',
        'Backprop sends blame backward so every weight adjusts proportionally.'
      ]
    },
    audio: {
      durationLabel: '~50 sec narrated summary',
      script:
        'A Neural Network is built from layers of simple mathematical units called neurons. Each layer multiplies inputs by learned weights, adds a bias, and applies a non-linear activation like ReLU so the network can capture curved, complex patterns. During training, backpropagation uses the calculus chain rule to measure how much each weight contributed to the error, and gradient descent updates those weights step by step.'
    }
  },
  'Model Evaluation': {
    stage: 'Stage 4 · Evaluation & Mastery',
    category: 'Evaluation',
    difficulty: 'Intermediate',
    duration: '14 min',
    tone: 'sage',
    prereqs: ['Random Forest', 'Neural Networks'],
    summary: 'Measure generalization reliably with splits, cross-validation, and task-specific metrics.',
    text: {
      overview:
        'Training accuracy alone can mislead you if a model memorizes training data. Model Evaluation uses held-out validation/test splits, k-fold cross-validation, confusion matrices, Precision/Recall/F1, and ROC-AUC to measure real-world generalization.',
      analogy:
        'Testing a student with brand-new practice exam questions they never saw while studying, rather than grading them on memorized homework problems.',
      formula: 'Precision = TP/(TP+FP)   |   Recall = TP/(TP+FN)   |   F1 = 2*P*R/(P+R)',
      keyPoints: [
        'Never fit scalers or encoders on the full dataset before splitting—that causes data leakage.',
        'Accuracy can deceive on imbalanced datasets; check Precision, Recall, and F1-score.',
        'Use K-Fold Cross-Validation when datasets are small to get a reliable performance range.'
      ],
      pitfalls: 'Tuning hyperparameters repeatedly on the test set leaks test information into model choices.'
    },
    code: {
      title: 'Classification Report & Cross-Validation',
      snippet: `from sklearn.datasets import make_classification
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report

X, y = make_classification(n_samples=200, weights=[0.8, 0.2], random_state=42)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, stratify=y, test_size=0.25, random_state=42)

model = LogisticRegression()
cv_f1 = cross_val_score(model, X_tr, y_tr, cv=5, scoring="f1")
model.fit(X_tr, y_tr)

print("5-fold CV F1:", round(cv_f1.mean(), 3))
print(classification_report(y_te, model.predict(X_te), digits=3))`,
      demoOutput: `5-fold CV F1: 0.782
              precision    recall  f1-score   support
           0      0.927     0.950     0.938        40
           1      0.778     0.700     0.737        10
    accuracy                          0.900        50`
    },
    visual: {
      caption: 'Leakage-free evaluation pipeline with cross-validation and held-out test.',
      diagram:
        'flowchart TD\nA[Full Dataset]-->B[Train Split]\nA-->C[Final Held-Out Test Split]\nB-->D[5-Fold Cross Validation]\nD-->E[Tune Model & Pipeline]\nE-->F[Single Evaluation on Test Set]',
      mentalModel: [
        'Lock away the test set until all modeling decisions are final.',
        'Use cross-validation inside the training split to compare models.',
        'Pick metrics aligned with real costs of false positives vs false negatives.'
      ]
    },
    audio: {
      durationLabel: '~45 sec narrated summary',
      script:
        'Model Evaluation ensures your model actually generalizes to unseen data instead of memorizing the training set. Always split out a test set before preprocessing to prevent data leakage. For classification, look beyond raw accuracy—especially on imbalanced classes—by examining precision, recall, F1 score, and cross-validation averages.'
    }
  }
};

export const PLAYGROUND_SAMPLES = [
  {
    id: 'linear',
    filename: 'linear_regression.py',
    title: 'Linear Regression Fit',
    topic: 'Linear Regression',
    description: 'Fit a line to study hours vs scores and inspect MSE & R².',
    code: TOPIC_CONTENT['Linear Regression'].code.snippet,
    demoOutput: TOPIC_CONTENT['Linear Regression'].code.demoOutput
  },
  {
    id: 'logistic',
    filename: 'logistic_classifier.py',
    title: 'Logistic Classification',
    topic: 'Logistic Regression',
    description: 'Predict binary pass probabilities using sigmoid outputs.',
    code: TOPIC_CONTENT['Logistic Regression'].code.snippet,
    demoOutput: TOPIC_CONTENT['Logistic Regression'].code.demoOutput
  },
  {
    id: 'tree',
    filename: 'decision_tree.py',
    title: 'Decision Tree Depth Control',
    topic: 'Decision Trees',
    description: 'Limit tree depth on Iris dataset to prevent overfitting.',
    code: TOPIC_CONTENT['Decision Trees'].code.snippet,
    demoOutput: TOPIC_CONTENT['Decision Trees'].code.demoOutput
  },
  {
    id: 'kmeans',
    filename: 'kmeans_clustering.py',
    title: 'K-Means + StandardScaler',
    topic: 'K-Means Clustering',
    description: 'Scale features before grouping unlabeled points into clusters.',
    code: TOPIC_CONTENT['K-Means Clustering'].code.snippet,
    demoOutput: TOPIC_CONTENT['K-Means Clustering'].code.demoOutput
  },
  {
    id: 'nn',
    filename: 'neural_forward.py',
    title: 'Neural Net Forward Pass',
    topic: 'Neural Networks',
    description: 'Compute ReLU hidden activations and Sigmoid output in NumPy.',
    code: TOPIC_CONTENT['Neural Networks'].code.snippet,
    demoOutput: TOPIC_CONTENT['Neural Networks'].code.demoOutput
  }
];

export const STYLE_QUESTIONS = [
  {
    question: 'When learning a brand-new Machine Learning algorithm, what makes it click fastest for you?',
    options: [
      { label: 'Reading a crisp explanation with a relatable real-world analogy', mode: 'text' },
      { label: 'Inspecting a clean, runnable Python snippet line by line', mode: 'code' },
      { label: 'Seeing a diagram, graph, or flowchart of how data moves', mode: 'visual' },
      { label: 'Listening to someone walk through the core idea aloud', mode: 'audio' }
    ]
  },
  {
    question: 'Your model has unexpectedly high validation error. What is your first instinct?',
    options: [
      { label: 'Read documentation on assumptions and common failure modes', mode: 'text' },
      { label: 'Print shapes, metrics, and experiment with parameters in code', mode: 'code' },
      { label: 'Plot residuals, learning curves, or decision boundaries', mode: 'visual' },
      { label: 'Talk through the pipeline aloud or listen to a troubleshooting guide', mode: 'audio' }
    ]
  },
  {
    question: 'How do you best remember the difference between Precision and Recall?',
    options: [
      { label: 'Clear written definitions and contrast sentences', mode: 'text' },
      { label: 'Writing a small Python calculation on TP, FP, and FN', mode: 'code' },
      { label: 'Picturing a confusion matrix grid with highlighted cells', mode: 'visual' },
      { label: 'Repeating a short spoken mnemonic or audio summary', mode: 'audio' }
    ]
  },
  {
    question: 'Which 15-minute study activity feels most engaging to you?',
    options: [
      { label: 'Summarizing key formulas and takeaways in structured notes', mode: 'text' },
      { label: 'Modifying a Python playground script and checking outputs', mode: 'code' },
      { label: 'Sliding parameters on an interactive regression graph', mode: 'visual' },
      { label: 'Playing a narrated concept recap while following along', mode: 'audio' }
    ]
  },
  {
    question: 'Right before taking a topic quiz, how do you prefer to review?',
    options: [
      { label: 'Skim a bulleted concept cheat-sheet', mode: 'text' },
      { label: 'Trace through one end-to-end code example', mode: 'code' },
      { label: 'Review the architecture flowchart in your head', mode: 'visual' },
      { label: 'Listen to a quick 45-second audio recap', mode: 'audio' }
    ]
  }
];

export const MODE_META = {
  text: { label: 'Text', Icon: FileText, desc: 'Structured explanations, analogies & key formulas' },
  code: { label: 'Code', Icon: Code2, desc: 'Hands-on Python snippets & implementation patterns' },
  visual: { label: 'Visual', Icon: Eye, desc: 'Diagrams, mental models & interactive graphs' },
  audio: { label: 'Audio', Icon: Headphones, desc: 'Narrated walkthroughs & voice-first interaction' }
};

export const VOICE_FALLBACK_PROMPTS = [
  'Explain gradient descent in simple terms',
  'How does overfitting differ from underfitting?',
  'Show me Python code for Logistic Regression',
  'Why do we scale features before K-Means clustering?'
];

export function getInitials(name = '') {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return 'U';
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

export function isValidEmail(email) {
  return /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/.test(email.trim());
}

export function generateLinearDataset(preset, noise = 0.8, count = 12) {
  const pts = [];
  if (preset === 'study') {
    const base = [
      [1.0, 2.1], [1.8, 3.3], [2.4, 4.0], [3.1, 4.8], [3.9, 5.9], [4.5, 6.7],
      [5.2, 7.6], [6.0, 8.8], [6.7, 9.4], [7.4, 10.6], [8.1, 11.3], [9.0, 12.6],
      [1.4, 2.9], [2.8, 4.4], [4.2, 6.2], [5.6, 8.1], [6.3, 9.0], [7.8, 10.9],
      [8.5, 11.9], [9.3, 13.0], [0.8, 1.8], [3.5, 5.3], [4.9, 7.1], [7.0, 10.1]
    ];
    for (let i = 0; i < Math.min(count, base.length); i++) {
      const jitter = Math.sin(i * 1.9) * noise * 0.75;
      pts.push({ x: base[i][0], y: Number((base[i][1] + jitter).toFixed(2)) });
    }
    return pts;
  }
  if (preset === 'housing') {
    const base = [
      [1.2, 3.0], [1.7, 3.8], [2.3, 4.6], [2.9, 5.5], [3.4, 6.1], [4.1, 7.2],
      [4.8, 8.0], [5.5, 9.1], [6.2, 9.8], [6.9, 10.7], [7.6, 11.6], [8.4, 12.7],
      [1.5, 3.5], [2.6, 5.0], [3.8, 6.7], [4.5, 7.5], [5.1, 8.4], [5.9, 9.5],
      [6.5, 10.2], [7.2, 11.1], [8.0, 12.1], [8.9, 13.4], [9.2, 13.8], [2.0, 4.2]
    ];
    for (let i = 0; i < Math.min(count, base.length); i++) {
      const jitter = Math.cos(i * 2.3) * noise * 0.85;
      pts.push({ x: base[i][0], y: Number((base[i][1] + jitter).toFixed(2)) });
    }
    return pts;
  }
  for (let i = 0; i < count; i++) {
    const x = Number((0.7 + (i * 8.6) / Math.max(count - 1, 1)).toFixed(2));
    const deterministicNoise = (Math.sin(i * 2.7 + 0.4) + Math.cos(i * 1.3)) * 0.55 * noise;
    const y = Number((1.4 * x + 1.5 + deterministicNoise).toFixed(2));
    pts.push({ x, y });
  }
  return pts;
}

export function safeSimulatePythonPrint(code) {
  const prints = [];
  const regex = /print\(([^)]+)\)/g;
  let match;
  while ((match = regex.exec(code)) !== null) {
    const rawArg = match[1].trim();
    const quoted = rawArg.match(/^(?:f?["'])(.*)(?:["'])$/);
    if (quoted) {
      prints.push(quoted[1].replace(/\{[^}]+\}/g, '<value>'));
    } else {
      prints.push(`[Expression preview] ${rawArg}`);
    }
  }
  return prints;
}
