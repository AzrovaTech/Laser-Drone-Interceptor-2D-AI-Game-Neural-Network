import math
import random
import pygame
from data import Data
from pathlib import Path
import numpy as np
from safetensors.numpy import save_file

weights = []
bias = []
neurals = [10, 5, 2]
epochs = 5
training_rate = 0.1
width = 1366
height = 768

def xavier_function(input_neurals, output_neurals):
    limit = math.sqrt(2 / (input_neurals + output_neurals))
    return limit

def sigmoid_function(z):
    return 1 / (1 + math.exp(-z))

def MSE(prediction, target):
    sum_square = 0
    for i in range(len(target)):
        sum_square += (prediction[i] - target[i]) ** 2
    return sum_square / len(target)


for layer in range(1 , len(neurals)):
    previous_layer = layer-1
    limit = xavier_function(neurals[previous_layer], neurals[layer])
    weights.append([[random.uniform(-limit,limit) for wire in range(neurals[previous_layer])] for neural in range(neurals[layer])])
    bias.append([0.0 for neural in range(neurals[layer])])

def forward_propagation(data):
    activations = []
    activations.append(data)

    for layer in range(len(weights)):
        current_activations = []
        for neural in range(len(weights[layer])):
            z = bias[layer][neural]
            for wire in range(len(weights[layer][neural])):
                z += weights[layer][neural][wire] * activations[layer][wire]

            current_activations.append(sigmoid_function(z))
        activations.append(current_activations)
    return activations

def backpropagation(activations, target):
    deltas = [[0.0 for neural in range(len(weights[layer]))] for layer in range(len(weights))]

    target = [
        target[0] / width,
        target[1] / height
    ]

    derivative_sigmoid_x = activations[-1][0] * (1 - activations[-1][0])
    derivative_sigmoid_y = activations[-1][1] * (1 - activations[-1][1])
    deltas[-1][0] = (activations[-1][0] - target[0]) * derivative_sigmoid_x
    deltas[-1][1] = (activations[-1][1] - target[1]) * derivative_sigmoid_y
    error = MSE(activations[-1], target)

    for layer in range(len(deltas) - 2, -1, -1):
        for neural in range(len(weights[layer])):
            sum_weights = 0
            for wire in range(len(weights[layer+1])):
                sum_weights += deltas[layer + 1][wire] * weights[layer + 1][wire][neural]
            derivative_z = activations[layer+1][neural] * (1 - activations[layer+1][neural])
            delta = derivative_z * sum_weights
            deltas[layer][neural] = delta
    return deltas
            

def update_weights(activations ,deltas):
    for layer in range(len(weights)):
        for neural in range(len(weights[layer])):
            for wire in range(len(weights[layer][neural])):
                weights[layer][neural][wire] -= training_rate * activations[layer][wire] * deltas[layer][neural]
            bias[layer][neural] -= training_rate * deltas[layer][neural]

def train():
    data_class = Data()
    data_class.load()
    data = data_class.data
    for epoch in range(epochs):
        current_batch = 0
        for data_round in data:
            data_count = len(data_round)
            if data_count >= 5:
                for position_i in range(len(data_round)):
                    if (position_i < data_count - 5):
                        forward_data = []
                        for i in range(position_i, position_i + 5):
                            forward_data.extend((data_round[i][0] / width, data_round[i][1] / height))
                        activations = forward_propagation(forward_data)
                        deltas = backpropagation(activations, data_round[i+1])
                        update_weights(activations ,deltas)

    model_path = Path(__file__).resolve().parent / 'model.safetensors'

    model_data = {}
    for layer in range(len(weights)):
        model_data[f'weights_{layer}'] = np.array(weights[layer], dtype=np.float64)
        model_data[f'bias_{layer}'] = np.array(bias[layer], dtype=np.float64)

    model_data['layer_count'] = np.array(len(weights), dtype=np.int64)

    model_data['architecture'] = np.array(neurals, dtype=np.int64)

    save_file(model_data, str(model_path))
